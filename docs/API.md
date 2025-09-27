# API Documentation

## Overview

Grid Futures Trader provides a RESTful API built with FastAPI, offering comprehensive endpoints for strategy management, monitoring, and exchange integration.

## Base URL

- Development: `http://localhost:8000`
- Production: `https://your-domain.com`

## Authentication

All API endpoints require proper authentication headers:

```http
Authorization: Bearer <your-api-token>
X-API-Key: <your-api-key>
```

## API Endpoints

### Strategies

#### Create Strategy
```http
POST /api/v1/strategies
Content-Type: application/json

{
  "name": "BTC Grid Strategy",
  "symbol": "BTC_USDT",
  "peak_price": 45000.0,
  "capital_usdt": 1000.0,
  "step_pct": 2.0,
  "range_pct": 20.0,
  "tp_pct": 1.5,
  "leverage": 1
}
```

**Response:**
```json
{
  "id": "uuid",
  "name": "BTC Grid Strategy",
  "status": "draft",
  "grid_levels": 11,
  "created_at": "2024-01-01T00:00:00Z"
}
```

#### List Strategies
```http
GET /api/v1/strategies?status=active&symbol=BTC_USDT
```

**Response:**
```json
{
  "strategies": [
    {
      "id": "uuid",
      "name": "BTC Grid Strategy",
      "symbol": "BTC_USDT",
      "status": "active",
      "pnl_total": 125.50,
      "pnl_24h": 15.25,
      "created_at": "2024-01-01T00:00:00Z"
    }
  ],
  "total": 1
}
```

#### Get Strategy Details
```http
GET /api/v1/strategies/{strategy_id}
```

**Response:**
```json
{
  "id": "uuid",
  "name": "BTC Grid Strategy",
  "symbol": "BTC_USDT",
  "parameters": {
    "peak_price": 45000.0,
    "capital_usdt": 1000.0,
    "step_pct": 2.0,
    "range_pct": 20.0,
    "tp_pct": 1.5
  },
  "status": "active",
  "statistics": {
    "pnl_total": 125.50,
    "pnl_24h": 15.25,
    "cycles_completed": 8,
    "active_buy_orders": 5,
    "active_sell_orders": 3
  },
  "grid_levels": [
    {
      "level_index": 0,
      "level_price": 45000.0,
      "allocated_usdt": 90.91,
      "qty": 0.002,
      "buy_status": "filled",
      "tp_status": "pending",
      "cycles_completed": 2
    }
  ]
}
```

#### Update Strategy
```http
PUT /api/v1/strategies/{strategy_id}
Content-Type: application/json

{
  "name": "Updated BTC Grid Strategy",
  "tp_pct": 2.0
}
```

#### Strategy Actions
```http
POST /api/v1/strategies/{strategy_id}/activate
POST /api/v1/strategies/{strategy_id}/pause
POST /api/v1/strategies/{strategy_id}/stop
```

#### Delete Strategy
```http
DELETE /api/v1/strategies/{strategy_id}
```

### Grid Management

#### Recalculate Grid
```http
POST /api/v1/strategies/{strategy_id}/grid/recalc
Content-Type: application/json

{
  "peak_price": 46000.0,
  "step_pct": 1.5
}
```

#### Get Grid Levels
```http
GET /api/v1/strategies/{strategy_id}/grid/levels
```

### Statistics

#### Overview Statistics
```http
GET /api/v1/stats/overview
```

**Response:**
```json
{
  "total_pnl_24h": 245.75,
  "active_strategies": 5,
  "active_buy_orders": 25,
  "active_sell_orders": 18,
  "total_capital_deployed": 15000.0,
  "success_rate": 0.85
}
```

#### Strategy Statistics
```http
GET /api/v1/stats/strategy/{strategy_id}?period=24h
```

#### Events Log
```http
GET /api/v1/stats/events?limit=50&level=INFO
```

### Exchange Integration

#### Available Symbols
```http
GET /api/v1/exchange/symbols
```

**Response:**
```json
{
  "symbols": [
    {
      "symbol": "BTC_USDT",
      "base_asset": "BTC",
      "quote_asset": "USDT",
      "price_precision": 2,
      "quantity_precision": 6,
      "min_quantity": 0.0001,
      "tick_size": 0.01
    }
  ]
}
```

#### Account Balance
```http
GET /api/v1/exchange/balance
```

**Response:**
```json
{
  "balances": [
    {
      "asset": "USDT",
      "free": 5000.0,
      "locked": 2000.0,
      "total": 7000.0
    }
  ]
}
```

#### Exchange Health
```http
GET /api/v1/exchange/ping
```

## WebSocket API

### Connection
```javascript
const ws = new WebSocket('ws://localhost:8000/ws/stream');
```

### Subscriptions

#### Strategy Updates
```json
{
  "action": "subscribe",
  "channel": "strategy_updates",
  "strategy_id": "uuid"
}
```

#### Market Data
```json
{
  "action": "subscribe",
  "channel": "ticker",
  "symbol": "BTC_USDT"
}
```

#### Events Stream
```json
{
  "action": "subscribe",
  "channel": "events",
  "level": "INFO"
}
```

### Message Format

```json
{
  "channel": "strategy_updates",
  "data": {
    "strategy_id": "uuid",
    "event_type": "order_filled",
    "timestamp": "2024-01-01T00:00:00Z",
    "details": {
      "level_index": 3,
      "side": "buy",
      "price": 44100.0,
      "quantity": 0.002
    }
  }
}
```

## Error Handling

All API endpoints return standardized error responses:

```json
{
  "error": {
    "code": "VALIDATION_ERROR",
    "message": "Invalid strategy parameters",
    "details": {
      "field": "step_pct",
      "reason": "Must be greater than 0"
    }
  },
  "timestamp": "2024-01-01T00:00:00Z",
  "request_id": "uuid"
}
```

### Common Error Codes

- `VALIDATION_ERROR` - Invalid request parameters
- `STRATEGY_NOT_FOUND` - Strategy does not exist
- `INSUFFICIENT_BALANCE` - Not enough funds
- `EXCHANGE_ERROR` - Gate.io API error
- `RATE_LIMIT_EXCEEDED` - Too many requests
- `UNAUTHORIZED` - Invalid authentication

## Rate Limits

- API requests: 100 requests per minute per IP
- WebSocket connections: 10 concurrent connections per user
- Strategy operations: 5 operations per minute per strategy

## SDK Examples

### Python
```python
import httpx

client = httpx.AsyncClient(base_url="http://localhost:8000")

# Create strategy
response = await client.post("/api/v1/strategies", json={
    "name": "My Grid Strategy",
    "symbol": "BTC_USDT",
    "peak_price": 45000.0,
    "capital_usdt": 1000.0,
    "step_pct": 2.0,
    "range_pct": 20.0,
    "tp_pct": 1.5
})

strategy = response.json()
print(f"Created strategy: {strategy['id']}")
```

### JavaScript
```javascript
const response = await fetch('/api/v1/strategies', {
  method: 'POST',
  headers: {
    'Content-Type': 'application/json',
    'Authorization': 'Bearer your-token'
  },
  body: JSON.stringify({
    name: 'My Grid Strategy',
    symbol: 'BTC_USDT',
    peak_price: 45000.0,
    capital_usdt: 1000.0,
    step_pct: 2.0,
    range_pct: 20.0,
    tp_pct: 1.5
  })
});

const strategy = await response.json();
console.log('Created strategy:', strategy.id);
```