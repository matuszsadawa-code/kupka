# System Architecture Documentation

## Overview

Grid Futures Trader is built using Clean Architecture principles with clear separation of concerns across multiple layers. The system is designed for scalability, maintainability, and testability.

## Architecture Layers

### 1. Presentation Layer (`app/presentation/`)

**Responsibilities:**
- User interface (web panel)
- API endpoints (REST + WebSocket)
- Request/response handling
- Input validation and serialization

**Components:**
- **Web UI**: Jinja2 templates with modern dark theme
- **API v1**: FastAPI REST endpoints
- **WebSocket**: Real-time data streaming
- **Static Assets**: CSS, JavaScript, images

**Technologies:**
- FastAPI for API framework
- Jinja2 for server-side templating
- WebSocket for real-time communication
- TradingView widgets for charting

### 2. Core Layer (`app/core/`)

**Responsibilities:**
- Business logic and domain rules
- Application services and use cases
- Domain entities and value objects
- Shared utilities and helpers

**Components:**

#### Domain (`app/core/domain/`)
- **Entities**: Strategy, GridOrder, Fill, Event
- **Value Objects**: Price, Quantity, Percentage
- **Domain Services**: Grid calculation logic
- **Business Rules**: Trading constraints and validations

#### Application (`app/core/application/`)
- **Use Cases**: Create strategy, start/stop trading, calculate PnL
- **Services**: Strategy management, order lifecycle, risk management
- **Interfaces**: Repository contracts, external service contracts

#### Shared (`app/core/shared/`)
- **Utils**: Mathematical calculations, formatting helpers
- **Constants**: Trading parameters, system limits
- **Exceptions**: Custom business exceptions

### 3. Infrastructure Layer (`app/infrastructure/`)

**Responsibilities:**
- External system integrations
- Data persistence
- Configuration management
- Cross-cutting concerns

**Components:**

#### External (`app/infrastructure/external/`)
- **Gate.io Integration**: REST client, WebSocket client
- **Market Data**: Price feeds, order book data
- **Notifications**: Email, webhook, alerts

#### Persistence (`app/infrastructure/persistence/`)
- **Database**: SQLAlchemy models and repositories
- **Migrations**: Alembic database schema management
- **Caching**: Redis for session and data caching

#### Configuration (`app/infrastructure/config/`)
- **Settings**: Environment-based configuration
- **Database**: Connection management
- **Logging**: Structured logging setup

## Data Flow Architecture

```
┌─────────────────┐    ┌─────────────────┐    ┌─────────────────┐
│   Presentation  │    │      Core       │    │ Infrastructure  │
│                 │    │                 │    │                 │
│  ┌───────────┐  │    │  ┌───────────┐  │    │  ┌───────────┐  │
│  │    Web    │  │    │  │  Domain   │  │    │  │ Gate.io   │  │
│  │    UI     │◄─┼────┼─►│  Logic    │◄─┼────┼─►│  Client   │  │
│  └───────────┘  │    │  └───────────┘  │    │  └───────────┘  │
│                 │    │                 │    │                 │
│  ┌───────────┐  │    │  ┌───────────┐  │    │  ┌───────────┐  │
│  │    API    │  │    │  │Application│  │    │  │ Database  │  │
│  │   v1      │◄─┼────┼─►│ Services  │◄─┼────┼─►│Repository │  │
│  └───────────┘  │    │  └───────────┘  │    │  └───────────┘  │
│                 │    │                 │    │                 │
│  ┌───────────┐  │    │  ┌───────────┐  │    │  ┌───────────┐  │
│  │ WebSocket │  │    │  │  Shared   │  │    │  │   Config  │  │
│  │ Streams   │◄─┼────┼─►│ Utilities │◄─┼────┼─►│ & Logging │  │
│  └───────────┘  │    │  └───────────┘  │    │  └───────────┘  │
└─────────────────┘    └─────────────────┘    └─────────────────┘
```

## Component Interactions

### 1. Strategy Creation Flow

```
User Input → API Validation → Domain Logic → Repository → Database
     ↓
Grid Calculation → Price Validation → Risk Assessment → Strategy Storage
```

### 2. Trading Execution Flow

```
Market Data → Strategy Runner → Order Manager → Exchange Client → Gate.io
     ↓              ↓              ↓              ↓
Event Log ← Fill Handler ← Order Status ← API Response ← Exchange
```

### 3. Real-time Updates Flow

```
Exchange WebSocket → Event Handler → Strategy Update → UI WebSocket → Frontend
```

## Database Schema

### Core Tables

```sql
-- Strategy configuration and state
CREATE TABLE strategies (
    id INTEGER PRIMARY KEY,
    name VARCHAR(100) NOT NULL,
    symbol VARCHAR(20) NOT NULL,
    peak_price DECIMAL(20,8) NOT NULL,
    capital_usdt DECIMAL(20,8) NOT NULL,
    step_pct DECIMAL(5,2) NOT NULL,
    range_pct DECIMAL(5,2) NOT NULL,
    tp_pct DECIMAL(5,2) NOT NULL,
    leverage INTEGER DEFAULT 1,
    status VARCHAR(20) NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    started_at TIMESTAMP NULL,
    notes TEXT
);

-- Individual grid level orders
CREATE TABLE grid_orders (
    id INTEGER PRIMARY KEY,
    strategy_id INTEGER NOT NULL,
    level_index INTEGER NOT NULL,
    level_price DECIMAL(20,8) NOT NULL,
    allocated_usdt DECIMAL(20,8) NOT NULL,
    qty DECIMAL(20,8) NOT NULL,
    
    -- Buy order state
    buy_order_id VARCHAR(100),
    buy_status VARCHAR(20) DEFAULT 'pending',
    buy_filled_qty DECIMAL(20,8) DEFAULT 0,
    buy_avg_price DECIMAL(20,8),
    
    -- Take profit state
    tp_order_id VARCHAR(100),
    tp_price DECIMAL(20,8),
    tp_status VARCHAR(20) DEFAULT 'idle',
    
    -- Lifecycle tracking
    cycles_completed INTEGER DEFAULT 0,
    last_event_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (strategy_id) REFERENCES strategies(id)
);

-- Order fill events
CREATE TABLE fills (
    id INTEGER PRIMARY KEY,
    exchange_order_id VARCHAR(100) NOT NULL,
    strategy_id INTEGER NOT NULL,
    grid_order_id INTEGER,
    side VARCHAR(10) NOT NULL,
    price DECIMAL(20,8) NOT NULL,
    qty DECIMAL(20,8) NOT NULL,
    fee DECIMAL(20,8) NOT NULL,
    fee_asset VARCHAR(10) NOT NULL,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (strategy_id) REFERENCES strategies(id),
    FOREIGN KEY (grid_order_id) REFERENCES grid_orders(id)
);

-- System events and logs
CREATE TABLE events (
    id INTEGER PRIMARY KEY,
    strategy_id INTEGER,
    grid_order_id INTEGER,
    event_type VARCHAR(50) NOT NULL,
    level VARCHAR(10) NOT NULL,
    message TEXT NOT NULL,
    payload JSON,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    
    FOREIGN KEY (strategy_id) REFERENCES strategies(id),
    FOREIGN KEY (grid_order_id) REFERENCES grid_orders(id)
);
```

## Service Layer Design

### 1. Strategy Service

```python
class StrategyService:
    def create_strategy(self, params: StrategyCreateRequest) -> Strategy
    def start_strategy(self, strategy_id: int) -> None
    def pause_strategy(self, strategy_id: int) -> None
    def stop_strategy(self, strategy_id: int) -> None
    def get_strategy_stats(self, strategy_id: int) -> StrategyStats
```

### 2. Grid Calculator Service

```python
class GridCalculatorService:
    def calculate_grid(self, params: GridParams) -> List[GridLevel]
    def validate_parameters(self, params: GridParams) -> ValidationResult
    def estimate_capital_usage(self, params: GridParams) -> CapitalEstimate
```

### 3. Order Lifecycle Service

```python
class OrderLifecycleService:
    def place_buy_orders(self, strategy_id: int) -> None
    def handle_buy_fill(self, fill_event: FillEvent) -> None
    def place_take_profit(self, grid_order: GridOrder) -> None
    def handle_tp_fill(self, fill_event: FillEvent) -> None
    def renew_buy_order(self, grid_order: GridOrder) -> None
```

### 4. Exchange Client Service

```python
class ExchangeClientService:
    def place_order(self, order: OrderRequest) -> OrderResponse
    def cancel_order(self, order_id: str) -> CancelResponse
    def get_order_status(self, order_id: str) -> OrderStatus
    def get_account_balance(self) -> Balance
    def subscribe_to_fills(self, callback: Callable) -> None
```

## Configuration Management

### Environment Variables

```bash
# Application
APP_ENV=development
APP_DEBUG=true
APP_HOST=0.0.0.0
APP_PORT=8000

# Database
DATABASE_URL=sqlite:///./grid_trader.db

# Gate.io API
GATEIO_API_KEY=your_api_key
GATEIO_SECRET_KEY=your_secret_key
GATEIO_PASSPHRASE=your_passphrase
GATEIO_SANDBOX=true

# Redis (optional)
REDIS_URL=redis://localhost:6379

# Logging
LOG_LEVEL=INFO
LOG_FORMAT=json

# Security
SECRET_KEY=your_secret_key
CORS_ORIGINS=http://localhost:3000,http://localhost:8000
```

### Settings Structure

```python
class Settings(BaseSettings):
    # Application settings
    app_name: str = "Grid Futures Trader"
    app_version: str = "1.0.0"
    debug: bool = False
    
    # Database settings
    database_url: str
    
    # Exchange settings
    gateio_api_key: str
    gateio_secret_key: str
    gateio_passphrase: str
    gateio_sandbox: bool = True
    
    # Trading settings
    max_strategies_per_symbol: int = 5
    max_grid_levels: int = 50
    min_capital_usdt: Decimal = Decimal("10")
    
    class Config:
        env_file = ".env"
```

## Security Considerations

### 1. API Security

- HMAC signature authentication for exchange API
- Rate limiting on all endpoints
- Input validation and sanitization
- CORS configuration for web interface

### 2. Data Protection

- Encrypted storage of API credentials
- No sensitive data in logs
- Secure session management
- Regular security audits

### 3. Trading Security

- Position size limits
- Maximum loss protection
- Order validation before submission
- Emergency stop mechanisms

## Scalability Design

### 1. Horizontal Scaling

- Stateless application design
- Database connection pooling
- Redis for shared state (if needed)
- Load balancer ready

### 2. Performance Optimization

- Async/await throughout the application
- Connection pooling for external APIs
- Efficient database queries with proper indexing
- Caching for frequently accessed data

### 3. Monitoring and Observability

- Structured logging with correlation IDs
- Prometheus metrics for monitoring
- Health check endpoints
- Performance profiling capabilities

## Deployment Architecture

### Development Environment

```
┌─────────────────┐
│   FastAPI App   │
│   (Port 8000)   │
└─────────────────┘
         │
┌─────────────────┐
│   SQLite DB     │
│   (Local File)  │
└─────────────────┘
```

### Production Environment

```
┌─────────────────┐    ┌─────────────────┐
│   Load Balancer │    │   Monitoring    │
│   (Nginx/HAProxy│    │  (Prometheus)   │
└─────────────────┘    └─────────────────┘
         │                       │
┌─────────────────┐    ┌─────────────────┐
│   FastAPI App   │    │   Log Aggregator│
│   (Multiple)    │    │   (ELK Stack)   │
└─────────────────┘    └─────────────────┘
         │                       │
┌─────────────────┐    ┌─────────────────┐
│   PostgreSQL    │    │   Redis Cache   │
│   (Primary/Replica) │    │   (Session Store) │
└─────────────────┘    └─────────────────┘
```

## Testing Strategy

### 1. Unit Tests

- Domain logic testing
- Service layer testing
- Utility function testing
- Mock external dependencies

### 2. Integration Tests

- Database operations
- Exchange API integration
- WebSocket connections
- End-to-end workflows

### 3. Performance Tests

- Load testing for API endpoints
- Stress testing for concurrent strategies
- Memory usage profiling
- Database query optimization

### 4. Security Tests

- Input validation testing
- Authentication/authorization testing
- SQL injection prevention
- XSS protection verification