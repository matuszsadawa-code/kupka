# Configuration Guide

> Note: The exchange integration has migrated from Gate.io to BingX Futures (USDT-M). Use the BingX variables below. Legacy Gate.io sections are retained for historical reference and may be removed later.

## BingX API Configuration

```bash
# BingX API Configuration
BINGX_API_KEY="your-bingx-api-key"
BINGX_SECRET_KEY="your-bingx-secret-key"

# REST endpoints
BINGX_BASE_URL="https://open-api.bingx.com"
BINGX_TESTNET_BASE_URL="https://open-api-vst.bingx.com"

# WebSocket endpoints
BINGX_WS_URL="wss://open-api-swap.bingx.com/market"
BINGX_TESTNET_WS_URL="wss://open-api-swap-vst.bingx.com/market"

# Use testnet by default (recommended for development)
BINGX_TESTNET=true

# Networking and rate limits
REQUEST_TIMEOUT=30
RATE_LIMIT_REQUESTS_PER_SECOND=10
```

## Environment Variables

The application uses environment variables for configuration. Create a `.env` file in the project root with the following variables:

### Required Configuration

```bash
# Application Settings
APP_NAME="Grid Futures Trader"
APP_VERSION="1.0.0"
APP_ENV="development"  # development, staging, production
DEBUG=true
SECRET_KEY="your-secret-key-here"

# Server Configuration
HOST="0.0.0.0"
PORT=8000
WORKERS=1
RELOAD=true

# Database Configuration
DATABASE_URL="sqlite+aiosqlite:///./data/grid_trader.db"
# For PostgreSQL: postgresql+asyncpg://user:password@localhost:5432/grid_trader
# For MySQL: mysql+aiomysql://user:password@localhost:3306/grid_trader

# Redis Configuration (optional)
REDIS_URL="redis://localhost:6379/0"
REDIS_PASSWORD=""
REDIS_DB=0

# Gate.io API Configuration
GATE_IO_API_KEY="your-api-key"
GATE_IO_API_SECRET="your-api-secret"
GATE_IO_BASE_URL="https://api.gateio.ws"
GATE_IO_WS_URL="wss://api.gateio.ws/ws/v4/"
GATE_IO_TESTNET=false

# Trading Configuration
DEFAULT_LEVERAGE=1
MAX_STRATEGIES_PER_SYMBOL=5
MIN_CAPITAL_USDT=10
MAX_CAPITAL_USDT=100000
DEFAULT_STEP_PCT=2.0
DEFAULT_RANGE_PCT=20.0
DEFAULT_TP_PCT=1.5

# Risk Management
MAX_TOTAL_EXPOSURE_PCT=80
EMERGENCY_STOP_LOSS_PCT=50
MAX_ORDERS_PER_STRATEGY=50
ORDER_TIMEOUT_SECONDS=300

# Logging Configuration
LOG_LEVEL="INFO"  # DEBUG, INFO, WARNING, ERROR, CRITICAL
LOG_FILE="logs/app.log"
LOG_ROTATION="10 MB"
LOG_RETENTION="30 days"
STRUCTURED_LOGGING=true

# Monitoring and Metrics
ENABLE_METRICS=true
METRICS_PORT=9090
PROMETHEUS_NAMESPACE="grid_trader"

# WebSocket Configuration
WS_HEARTBEAT_INTERVAL=30
WS_RECONNECT_ATTEMPTS=5
WS_RECONNECT_DELAY=5

# Rate Limiting
API_RATE_LIMIT="100/minute"
EXCHANGE_RATE_LIMIT="10/second"

# Security
CORS_ORIGINS="http://localhost:3000,http://localhost:8000"
ALLOWED_HOSTS="localhost,127.0.0.1"
SECURE_COOKIES=false
SESSION_TIMEOUT=3600

# Email Notifications (optional)
SMTP_HOST=""
SMTP_PORT=587
SMTP_USERNAME=""
SMTP_PASSWORD=""
SMTP_USE_TLS=true
FROM_EMAIL=""

# Webhook Notifications (optional)
WEBHOOK_URL=""
WEBHOOK_SECRET=""

# Development Settings
MOCK_EXCHANGE=false
SIMULATION_MODE=false
ENABLE_PROFILING=false
```

### Environment-Specific Configurations

#### Development (.env.dev)

```bash
APP_ENV="development"
DEBUG=true
LOG_LEVEL="DEBUG"
RELOAD=true
DATABASE_URL="sqlite+aiosqlite:///./data/dev.db"
GATE_IO_TESTNET=true
MOCK_EXCHANGE=true
SIMULATION_MODE=true
```

#### Testing (.env.test)

```bash
APP_ENV="testing"
DEBUG=false
LOG_LEVEL="WARNING"
DATABASE_URL="sqlite+aiosqlite:///:memory:"
MOCK_EXCHANGE=true
SIMULATION_MODE=true
REDIS_URL="redis://localhost:6379/1"
```

#### Production (.env.prod)

```bash
APP_ENV="production"
DEBUG=false
LOG_LEVEL="INFO"
RELOAD=false
WORKERS=4
DATABASE_URL="postgresql+asyncpg://user:password@localhost:5432/grid_trader"
GATE_IO_TESTNET=false
MOCK_EXCHANGE=false
SIMULATION_MODE=false
SECURE_COOKIES=true
```

## Configuration Classes

### Settings Structure

```python
# app/config/settings.py
from pydantic import BaseSettings, Field, validator
from typing import List, Optional
from enum import Enum

class Environment(str, Enum):
    DEVELOPMENT = "development"
    STAGING = "staging"
    PRODUCTION = "production"
    TESTING = "testing"

class DatabaseSettings(BaseSettings):
    url: str = Field(..., env="DATABASE_URL")
    echo: bool = Field(False, env="DATABASE_ECHO")
    pool_size: int = Field(5, env="DATABASE_POOL_SIZE")
    max_overflow: int = Field(10, env="DATABASE_MAX_OVERFLOW")
    pool_timeout: int = Field(30, env="DATABASE_POOL_TIMEOUT")
    
    class Config:
        env_prefix = "DATABASE_"

class RedisSettings(BaseSettings):
    url: str = Field("redis://localhost:6379/0", env="REDIS_URL")
    password: Optional[str] = Field(None, env="REDIS_PASSWORD")
    db: int = Field(0, env="REDIS_DB")
    max_connections: int = Field(10, env="REDIS_MAX_CONNECTIONS")
    
    class Config:
        env_prefix = "REDIS_"

class GateIOSettings(BaseSettings):
    api_key: str = Field(..., env="GATE_IO_API_KEY")
    api_secret: str = Field(..., env="GATE_IO_API_SECRET")
    base_url: str = Field("https://api.gateio.ws", env="GATE_IO_BASE_URL")
    ws_url: str = Field("wss://api.gateio.ws/ws/v4/", env="GATE_IO_WS_URL")
    testnet: bool = Field(False, env="GATE_IO_TESTNET")
    timeout: int = Field(30, env="GATE_IO_TIMEOUT")
    
    class Config:
        env_prefix = "GATE_IO_"

class TradingSettings(BaseSettings):
    default_leverage: int = Field(1, env="DEFAULT_LEVERAGE")
    max_strategies_per_symbol: int = Field(5, env="MAX_STRATEGIES_PER_SYMBOL")
    min_capital_usdt: float = Field(10.0, env="MIN_CAPITAL_USDT")
    max_capital_usdt: float = Field(100000.0, env="MAX_CAPITAL_USDT")
    default_step_pct: float = Field(2.0, env="DEFAULT_STEP_PCT")
    default_range_pct: float = Field(20.0, env="DEFAULT_RANGE_PCT")
    default_tp_pct: float = Field(1.5, env="DEFAULT_TP_PCT")
    
    @validator('default_leverage')
    def validate_leverage(cls, v):
        if not 1 <= v <= 20:
            raise ValueError('Leverage must be between 1 and 20')
        return v
    
    class Config:
        env_prefix = "TRADING_"

class RiskSettings(BaseSettings):
    max_total_exposure_pct: float = Field(80.0, env="MAX_TOTAL_EXPOSURE_PCT")
    emergency_stop_loss_pct: float = Field(50.0, env="EMERGENCY_STOP_LOSS_PCT")
    max_orders_per_strategy: int = Field(50, env="MAX_ORDERS_PER_STRATEGY")
    order_timeout_seconds: int = Field(300, env="ORDER_TIMEOUT_SECONDS")
    
    class Config:
        env_prefix = "RISK_"

class LoggingSettings(BaseSettings):
    level: str = Field("INFO", env="LOG_LEVEL")
    file: str = Field("logs/app.log", env="LOG_FILE")
    rotation: str = Field("10 MB", env="LOG_ROTATION")
    retention: str = Field("30 days", env="LOG_RETENTION")
    structured: bool = Field(True, env="STRUCTURED_LOGGING")
    
    class Config:
        env_prefix = "LOG_"

class SecuritySettings(BaseSettings):
    secret_key: str = Field(..., env="SECRET_KEY")
    cors_origins: List[str] = Field(["*"], env="CORS_ORIGINS")
    allowed_hosts: List[str] = Field(["*"], env="ALLOWED_HOSTS")
    secure_cookies: bool = Field(False, env="SECURE_COOKIES")
    session_timeout: int = Field(3600, env="SESSION_TIMEOUT")
    
    @validator('cors_origins', pre=True)
    def parse_cors_origins(cls, v):
        if isinstance(v, str):
            return [origin.strip() for origin in v.split(',')]
        return v
    
    @validator('allowed_hosts', pre=True)
    def parse_allowed_hosts(cls, v):
        if isinstance(v, str):
            return [host.strip() for host in v.split(',')]
        return v
    
    class Config:
        env_prefix = "SECURITY_"

class Settings(BaseSettings):
    # Application
    app_name: str = Field("Grid Futures Trader", env="APP_NAME")
    app_version: str = Field("1.0.0", env="APP_VERSION")
    environment: Environment = Field(Environment.DEVELOPMENT, env="APP_ENV")
    debug: bool = Field(False, env="DEBUG")
    
    # Server
    host: str = Field("0.0.0.0", env="HOST")
    port: int = Field(8000, env="PORT")
    workers: int = Field(1, env="WORKERS")
    reload: bool = Field(False, env="RELOAD")
    
    # Sub-configurations
    database: DatabaseSettings = DatabaseSettings()
    redis: RedisSettings = RedisSettings()
    gate_io: GateIOSettings = GateIOSettings()
    trading: TradingSettings = TradingSettings()
    risk: RiskSettings = RiskSettings()
    logging: LoggingSettings = LoggingSettings()
    security: SecuritySettings = SecuritySettings()
    
    # Monitoring
    enable_metrics: bool = Field(True, env="ENABLE_METRICS")
    metrics_port: int = Field(9090, env="METRICS_PORT")
    
    # Features
    mock_exchange: bool = Field(False, env="MOCK_EXCHANGE")
    simulation_mode: bool = Field(False, env="SIMULATION_MODE")
    
    @property
    def is_development(self) -> bool:
        return self.environment == Environment.DEVELOPMENT
    
    @property
    def is_production(self) -> bool:
        return self.environment == Environment.PRODUCTION
    
    @property
    def is_testing(self) -> bool:
        return self.environment == Environment.TESTING
    
    class Config:
        env_file = ".env"
        env_file_encoding = "utf-8"
        case_sensitive = False

# Singleton pattern for settings
_settings: Optional[Settings] = None

def get_settings() -> Settings:
    global _settings
    if _settings is None:
        _settings = Settings()
    return _settings
```

## Configuration Validation

### Environment Validation

```python
# app/config/validation.py
import os
from typing import List, Dict, Any
from pathlib import Path

class ConfigurationError(Exception):
    """Raised when configuration is invalid."""
    pass

def validate_environment() -> Dict[str, Any]:
    """Validate environment configuration."""
    errors = []
    warnings = []
    
    # Required variables
    required_vars = [
        "SECRET_KEY",
        "GATE_IO_API_KEY",
        "GATE_IO_API_SECRET",
        "DATABASE_URL"
    ]
    
    for var in required_vars:
        if not os.getenv(var):
            errors.append(f"Missing required environment variable: {var}")
    
    # Validate secret key strength
    secret_key = os.getenv("SECRET_KEY", "")
    if len(secret_key) < 32:
        warnings.append("SECRET_KEY should be at least 32 characters long")
    
    # Validate database URL format
    database_url = os.getenv("DATABASE_URL", "")
    if database_url and not any(db in database_url for db in ["sqlite", "postgresql", "mysql"]):
        errors.append("DATABASE_URL must specify a supported database type")
    
    # Validate API credentials format
    api_key = os.getenv("GATE_IO_API_KEY", "")
    if api_key and len(api_key) < 20:
        warnings.append("GATE_IO_API_KEY appears to be too short")
    
    # Validate numeric values
    numeric_vars = {
        "PORT": (1, 65535),
        "WORKERS": (1, 32),
        "DEFAULT_LEVERAGE": (1, 20),
        "MAX_STRATEGIES_PER_SYMBOL": (1, 100)
    }
    
    for var, (min_val, max_val) in numeric_vars.items():
        value = os.getenv(var)
        if value:
            try:
                num_value = int(value)
                if not min_val <= num_value <= max_val:
                    errors.append(f"{var} must be between {min_val} and {max_val}")
            except ValueError:
                errors.append(f"{var} must be a valid integer")
    
    # Validate percentage values
    percentage_vars = [
        "DEFAULT_STEP_PCT",
        "DEFAULT_RANGE_PCT",
        "DEFAULT_TP_PCT",
        "MAX_TOTAL_EXPOSURE_PCT"
    ]
    
    for var in percentage_vars:
        value = os.getenv(var)
        if value:
            try:
                pct_value = float(value)
                if not 0 < pct_value <= 100:
                    errors.append(f"{var} must be between 0 and 100")
            except ValueError:
                errors.append(f"{var} must be a valid number")
    
    # Validate file paths
    log_file = os.getenv("LOG_FILE", "logs/app.log")
    log_dir = Path(log_file).parent
    if not log_dir.exists():
        try:
            log_dir.mkdir(parents=True, exist_ok=True)
        except Exception as e:
            warnings.append(f"Cannot create log directory {log_dir}: {e}")
    
    if errors:
        raise ConfigurationError(f"Configuration errors: {'; '.join(errors)}")
    
    return {
        "errors": errors,
        "warnings": warnings,
        "status": "valid" if not errors else "invalid"
    }

def check_dependencies() -> Dict[str, bool]:
    """Check if required dependencies are available."""
    dependencies = {}
    
    # Check database connectivity
    try:
        from sqlalchemy import create_engine
        settings = get_settings()
        engine = create_engine(settings.database.url.replace("+aiosqlite", ""))
        engine.connect()
        dependencies["database"] = True
    except Exception:
        dependencies["database"] = False
    
    # Check Redis connectivity
    try:
        import redis
        settings = get_settings()
        r = redis.from_url(settings.redis.url)
        r.ping()
        dependencies["redis"] = True
    except Exception:
        dependencies["redis"] = False
    
    # Check Gate.io API connectivity
    try:
        import httpx
        settings = get_settings()
        response = httpx.get(f"{settings.gate_io.base_url}/api/v4/spot/time")
        dependencies["gate_io"] = response.status_code == 200
    except Exception:
        dependencies["gate_io"] = False
    
    return dependencies
```

## Configuration Management

### Dynamic Configuration

```python
# app/config/manager.py
import asyncio
from typing import Dict, Any, Optional
from datetime import datetime, timedelta
import json

class ConfigurationManager:
    """Manages dynamic configuration updates."""
    
    def __init__(self):
        self._config_cache: Dict[str, Any] = {}
        self._last_update: Optional[datetime] = None
        self._update_interval = timedelta(minutes=5)
    
    async def get_config(self, key: str, default: Any = None) -> Any:
        """Get configuration value with caching."""
        if self._should_refresh():
            await self._refresh_config()
        
        return self._config_cache.get(key, default)
    
    async def set_config(self, key: str, value: Any) -> None:
        """Set configuration value."""
        self._config_cache[key] = value
        await self._persist_config(key, value)
    
    async def _refresh_config(self) -> None:
        """Refresh configuration from database."""
        # Implementation would load from database
        # For now, just update timestamp
        self._last_update = datetime.utcnow()
    
    async def _persist_config(self, key: str, value: Any) -> None:
        """Persist configuration to database."""
        # Implementation would save to database
        pass
    
    def _should_refresh(self) -> bool:
        """Check if configuration should be refreshed."""
        if self._last_update is None:
            return True
        
        return datetime.utcnow() - self._last_update > self._update_interval

# Global configuration manager instance
config_manager = ConfigurationManager()
```

### Feature Flags

```python
# app/config/features.py
from enum import Enum
from typing import Dict, Any
import os

class FeatureFlag(str, Enum):
    ADVANCED_GRID_STRATEGIES = "advanced_grid_strategies"
    MULTI_EXCHANGE_SUPPORT = "multi_exchange_support"
    SOCIAL_TRADING = "social_trading"
    AUTOMATED_REBALANCING = "automated_rebalancing"
    RISK_ANALYTICS = "risk_analytics"
    MOBILE_NOTIFICATIONS = "mobile_notifications"

class FeatureManager:
    """Manages feature flags and gradual rollouts."""
    
    def __init__(self):
        self._flags: Dict[FeatureFlag, bool] = {
            FeatureFlag.ADVANCED_GRID_STRATEGIES: self._get_flag_value("FEATURE_ADVANCED_GRID", False),
            FeatureFlag.MULTI_EXCHANGE_SUPPORT: self._get_flag_value("FEATURE_MULTI_EXCHANGE", False),
            FeatureFlag.SOCIAL_TRADING: self._get_flag_value("FEATURE_SOCIAL_TRADING", False),
            FeatureFlag.AUTOMATED_REBALANCING: self._get_flag_value("FEATURE_AUTO_REBALANCING", True),
            FeatureFlag.RISK_ANALYTICS: self._get_flag_value("FEATURE_RISK_ANALYTICS", True),
            FeatureFlag.MOBILE_NOTIFICATIONS: self._get_flag_value("FEATURE_MOBILE_NOTIFICATIONS", False),
        }
    
    def is_enabled(self, flag: FeatureFlag) -> bool:
        """Check if feature flag is enabled."""
        return self._flags.get(flag, False)
    
    def enable_feature(self, flag: FeatureFlag) -> None:
        """Enable a feature flag."""
        self._flags[flag] = True
    
    def disable_feature(self, flag: FeatureFlag) -> None:
        """Disable a feature flag."""
        self._flags[flag] = False
    
    def get_all_flags(self) -> Dict[str, bool]:
        """Get all feature flags."""
        return {flag.value: enabled for flag, enabled in self._flags.items()}
    
    def _get_flag_value(self, env_var: str, default: bool) -> bool:
        """Get feature flag value from environment."""
        value = os.getenv(env_var, str(default)).lower()
        return value in ('true', '1', 'yes', 'on')

# Global feature manager instance
feature_manager = FeatureManager()
```

## Configuration Templates

### Docker Environment

```bash
# .env.docker
APP_ENV=production
DEBUG=false
HOST=0.0.0.0
PORT=8000
WORKERS=4

DATABASE_URL=postgresql+asyncpg://postgres:password@db:5432/grid_trader
REDIS_URL=redis://redis:6379/0

GATE_IO_API_KEY=${GATE_IO_API_KEY}
GATE_IO_API_SECRET=${GATE_IO_API_SECRET}
GATE_IO_TESTNET=false

LOG_LEVEL=INFO
LOG_FILE=/app/logs/app.log

CORS_ORIGINS=http://localhost:3000,https://yourdomain.com
SECURE_COOKIES=true
```

### Kubernetes ConfigMap

```yaml
# k8s/configmap.yaml
apiVersion: v1
kind: ConfigMap
metadata:
  name: grid-trader-config
  namespace: trading
data:
  APP_NAME: "Grid Futures Trader"
  APP_ENV: "production"
  HOST: "0.0.0.0"
  PORT: "8000"
  WORKERS: "4"
  
  DATABASE_URL: "postgresql+asyncpg://postgres:password@postgres-service:5432/grid_trader"
  REDIS_URL: "redis://redis-service:6379/0"
  
  GATE_IO_BASE_URL: "https://api.gateio.ws"
  GATE_IO_WS_URL: "wss://api.gateio.ws/ws/v4/"
  GATE_IO_TESTNET: "false"
  
  LOG_LEVEL: "INFO"
  LOG_FILE: "/app/logs/app.log"
  
  DEFAULT_LEVERAGE: "1"
  MAX_STRATEGIES_PER_SYMBOL: "5"
  MIN_CAPITAL_USDT: "10"
  MAX_CAPITAL_USDT: "100000"
  
  ENABLE_METRICS: "true"
  METRICS_PORT: "9090"
```

### Secrets Management

```yaml
# k8s/secrets.yaml
apiVersion: v1
kind: Secret
metadata:
  name: grid-trader-secrets
  namespace: trading
type: Opaque
data:
  SECRET_KEY: <base64-encoded-secret>
  GATE_IO_API_KEY: <base64-encoded-api-key>
  GATE_IO_API_SECRET: <base64-encoded-api-secret>
  DATABASE_PASSWORD: <base64-encoded-db-password>
  REDIS_PASSWORD: <base64-encoded-redis-password>
```

## Configuration Best Practices

### Security

1. **Never commit secrets to version control**
2. **Use environment-specific configuration files**
3. **Validate all configuration values**
4. **Use strong secret keys (32+ characters)**
5. **Rotate API keys regularly**
6. **Limit API key permissions**

### Performance

1. **Cache configuration values**
2. **Use connection pooling**
3. **Set appropriate timeouts**
4. **Configure rate limits**
5. **Monitor resource usage**

### Reliability

1. **Provide sensible defaults**
2. **Validate configuration on startup**
3. **Implement graceful degradation**
4. **Log configuration changes**
5. **Test configuration in staging**

### Monitoring

1. **Track configuration changes**
2. **Monitor feature flag usage**
3. **Alert on configuration errors**
4. **Measure performance impact**
5. **Audit access to sensitive settings**

## Troubleshooting

### Common Configuration Issues

1. **Missing environment variables**
   - Check `.env` file exists and is readable
   - Verify variable names match exactly
   - Ensure no trailing spaces in values

2. **Database connection failures**
   - Verify database URL format
   - Check database server is running
   - Confirm credentials are correct
   - Test network connectivity

3. **API authentication errors**
   - Verify API key and secret are correct
   - Check API key permissions
   - Ensure clock synchronization
   - Verify testnet/mainnet settings

4. **Performance issues**
   - Review connection pool settings
   - Check timeout configurations
   - Monitor resource limits
   - Verify rate limit settings

### Configuration Debugging

```python
# scripts/debug_config.py
from app.config.settings import get_settings
from app.config.validation import validate_environment, check_dependencies
import json

def debug_configuration():
    """Debug configuration issues."""
    print("=== Configuration Debug ===")
    
    # Load settings
    try:
        settings = get_settings()
        print("✓ Settings loaded successfully")
    except Exception as e:
        print(f"✗ Failed to load settings: {e}")
        return
    
    # Validate environment
    try:
        validation = validate_environment()
        print(f"✓ Environment validation: {validation['status']}")
        if validation['warnings']:
            print("Warnings:")
            for warning in validation['warnings']:
                print(f"  - {warning}")
    except Exception as e:
        print(f"✗ Environment validation failed: {e}")
    
    # Check dependencies
    try:
        deps = check_dependencies()
        print("Dependencies:")
        for dep, status in deps.items():
            status_icon = "✓" if status else "✗"
            print(f"  {status_icon} {dep}: {'OK' if status else 'FAILED'}")
    except Exception as e:
        print(f"✗ Dependency check failed: {e}")
    
    # Print sanitized configuration
    print("\n=== Current Configuration ===")
    config_dict = settings.dict()
    
    # Sanitize sensitive values
    sensitive_keys = ['api_key', 'api_secret', 'secret_key', 'password']
    for key, value in config_dict.items():
        if isinstance(value, dict):
            for sub_key in value:
                if any(sensitive in sub_key.lower() for sensitive in sensitive_keys):
                    value[sub_key] = "***REDACTED***"
        elif any(sensitive in key.lower() for sensitive in sensitive_keys):
            config_dict[key] = "***REDACTED***"
    
    print(json.dumps(config_dict, indent=2, default=str))

if __name__ == "__main__":
    debug_configuration()
```