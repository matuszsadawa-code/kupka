# Trading Logic Documentation

## Grid Trading Overview

Grid trading is a systematic trading strategy that places buy and sell orders at predetermined price intervals, creating a "grid" of orders. This strategy profits from market volatility by capturing small price movements.

## Core Concepts

### 1. Grid Parameters

- **Peak Price (Szczyt)**: Starting price from which the grid is drawn downward
- **Capital (Kapitał)**: Total budget allocated to the strategy
- **Step Percentage (Odstęp)**: Distance between grid levels as percentage
- **Range Percentage (Zakres)**: Total depth of the grid relative to peak price
- **Take Profit Percentage (TPs)**: Profit target for each individual order

### 2. Grid Calculation

```python
# Number of grid levels
levels_count = floor(range_pct / step_pct) + 1

# Capital allocation per level
capital_per_level = total_capital / levels_count

# Price levels calculation
for i in range(levels_count):
    level_pct = i * step_pct
    level_price = peak_price * (1 - level_pct / 100)
    quantity = capital_per_level / level_price
    tp_price = level_price * (1 + tp_pct / 100)
```

### 3. Example Calculation

**Parameters:**
- Peak Price: 45,000 USDT
- Capital: 1,000 USDT
- Step: 2%
- Range: 20%
- TP: 1.5%

**Result:**
- Levels: 11 (0%, 2%, 4%, ..., 20%)
- Capital per level: 90.91 USDT

| Level | Price (USDT) | Quantity | TP Price (USDT) |
|-------|--------------|----------|-----------------|
| 0     | 45,000       | 0.00202  | 45,675          |
| 1     | 44,100       | 0.00206  | 44,762          |
| 2     | 43,200       | 0.00210  | 43,848          |
| ...   | ...          | ...      | ...             |
| 10    | 36,000       | 0.00253  | 36,540          |

## Order Lifecycle

### 1. Initial Setup

When a strategy is activated:
1. Calculate all grid levels based on parameters
2. Place Limit Buy orders at each level price
3. Set order type to `GTC` (Good Till Cancelled)
4. Use `post-only` flag when available (maker preference)

### 2. Buy Order Execution

When a Buy order is filled:
1. Record the fill event with actual price and quantity
2. Calculate realized entry price (may differ from limit price)
3. Immediately place Take Profit order (Limit Sell, Reduce-Only)
4. Update grid level status: `buy_status = filled`, `tp_status = pending`

### 3. Take Profit Execution

When a Take Profit order is filled:
1. Record the fill event and calculate realized PnL
2. Increment `cycles_completed` counter for the level
3. Immediately place new Limit Buy order at the same level price
4. Update grid level status: `tp_status = filled`, `buy_status = pending`

### 4. Order Renewal Cycle

```
[Initial] → Buy Pending → Buy Filled → TP Pending → TP Filled → Buy Pending (cycle repeats)
```

## Risk Management

### 1. Position Sizing

- Each grid level uses equal capital allocation
- Quantity is calculated based on allocated capital and level price
- Lower prices result in higher quantities (more contracts)

### 2. Capital Controls

- Total deployed capital never exceeds strategy allocation
- Each strategy operates independently with its own capital
- No cross-strategy margin sharing

### 3. Order Management

- Maximum of one active Buy OR one active TP per level
- Never both Buy and TP active simultaneously on same level
- Automatic order cancellation on strategy pause/stop

### 4. Error Handling

- Failed orders trigger retry mechanism with exponential backoff
- Maximum retry attempts: 3 per order
- Persistent failures logged and reported to monitoring

## PnL Calculation

### 1. Realized PnL per Cycle

```python
# For each completed Buy → TP cycle
realized_pnl = (tp_fill_price - buy_fill_price) * quantity - total_fees

# Fees include both buy and sell transaction costs
total_fees = buy_fee + sell_fee
```

### 2. Strategy PnL

```python
# Total strategy PnL
strategy_pnl = sum(realized_pnl for all completed cycles)

# ROI calculation
roi = (strategy_pnl / initial_capital) * 100
```

### 3. Performance Metrics

- **Total PnL**: Sum of all realized profits/losses
- **24h PnL**: Profits/losses in last 24 hours
- **Cycle Count**: Number of completed Buy→TP cycles
- **Success Rate**: Percentage of profitable cycles
- **Average Cycle Time**: Time from Buy fill to TP fill
- **Fee Ratio**: Total fees as percentage of PnL

## Advanced Features

### 1. Multi-Strategy Support

- Multiple strategies can run on the same trading pair
- Each strategy maintains independent grid and capital
- No interference between strategies

### 2. Dynamic Grid Management

- Grid remains stationary (no automatic repositioning)
- Manual grid adjustment requires strategy restart
- Price drift outside grid range doesn't trigger auto-adjustment

### 3. Leverage Support

- Optional leverage multiplier (default: 1x)
- Increases position size without additional capital
- Higher risk/reward ratio

### 4. Market Conditions Adaptation

- Strategy continues regardless of market direction
- Profits from volatility in both up and down markets
- No directional bias (market neutral)

## Best Practices

### 1. Parameter Selection

- **Step Size**: 1-3% for volatile markets, 0.5-1% for stable markets
- **Range**: 15-30% to capture significant price movements
- **Take Profit**: 0.5-2% depending on market volatility and fees
- **Capital**: Never risk more than you can afford to lose

### 2. Market Conditions

- **Ideal**: Sideways/ranging markets with regular volatility
- **Challenging**: Strong trending markets (one direction)
- **Avoid**: Extremely low volatility or market manipulation events

### 3. Monitoring

- Regular review of strategy performance
- Adjust parameters based on market conditions
- Monitor exchange connectivity and order execution

### 4. Risk Controls

- Set maximum loss limits per strategy
- Diversify across multiple trading pairs
- Maintain adequate account balance for margin requirements
- Regular backup of strategy configurations and performance data

## Technical Implementation

### 1. Order Types

- **Buy Orders**: Limit orders with GTC time-in-force
- **Take Profit**: Limit orders with Reduce-Only flag
- **Post-Only**: Preferred for maker fee rates

### 2. Exchange Integration

- Real-time order status monitoring via WebSocket
- Automatic reconnection and resubscription
- Rate limit compliance and request throttling
- HMAC signature authentication

### 3. Data Persistence

- All orders and fills stored in database
- Strategy state maintained across application restarts
- Historical performance data for analysis
- Event logging for audit trail

### 4. Monitoring and Alerts

- Real-time strategy status updates
- Performance metrics calculation
- Error detection and notification
- Health checks for exchange connectivity