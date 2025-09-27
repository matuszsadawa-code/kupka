"""
Application configuration settings
"""
import os
from pathlib import Path
from typing import List, Optional, Any

from pydantic import BaseModel, Field, field_validator
from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    """Application settings"""

    # Application
    app_name: str = "Grid Futures Trader"
    app_version: str = "1.0.0"
    debug: bool = False

    # Database
    database_url: str = "sqlite:///C:/Users/matsa/Desktop/kupka/grid_trader.db"
    database_echo: bool = False

    # Gate.io API
    gate_api_key: Optional[str] = None
    gate_api_secret: Optional[str] = None
    gate_secret_key: Optional[str] = None
    gate_base_url: str = "https://api.gateio.ws"
    gate_ws_url: str = "wss://api.gateio.ws/ws/v4/"
    gate_testnet: bool = True

    # Gate.io Testnet
    gate_testnet_api_key: Optional[str] = None
    gate_testnet_secret_key: Optional[str] = None
    gate_testnet_base_url: str = "https://fx-api-testnet.gateio.ws/api/v4"
    gate_testnet_ws_url: str = "wss://ws-testnet.gate.com/v4/ws/futures/usdt"
    gate_testnet_futures_base_url: str = (
        "https://fx-api-testnet.gateio.ws/api/v4/futures"
    )

    # Gate.io Production
    gate_prod_api_key: Optional[str] = None
    gate_prod_secret_key: Optional[str] = None
    gate_prod_base_url: str = "https://api.gateio.ws/api/v4"
    gate_prod_ws_url: str = "wss://fx-ws.gateio.ws/v4/ws/usdt"
    gate_prod_futures_base_url: str = "https://api.gateio.ws/api/v4/futures"

    # BingX (USDT-M Perp)
    bingx_api_key: Optional[str] = None
    bingx_secret_key: Optional[str] = None
    bingx_base_url: str = "https://open-api.bingx.com"
    bingx_testnet_base_url: str = "https://open-api-vst.bingx.com"
    bingx_ws_url: str = "wss://open-api-swap.bingx.com/market"
    bingx_testnet_ws_url: str = "wss://open-api-swap-vst.bingx.com/market"
    bingx_testnet: bool = True

    # General settings
    use_testnet: bool = False
    default_settle: str = "usdt"
    max_retries: int = 3
    request_timeout: int = 30
    rate_limit_requests_per_second: int = 10
    environment: str = "development"

    # Security
    secret_key: str = "your-secret-key-change-in-production"
    access_token_expire_minutes: int = 30

    # Redis (for caching and queues)
    redis_url: str = "redis://localhost:6379/0"

    # Logging
    log_level: str = "INFO"
    log_format: str = "json"

    # Rate limiting
    rate_limit_per_minute: int = 60

    # WebSocket
    ws_heartbeat_interval: int = 30
    ws_reconnect_delay: int = 5
    ws_max_reconnect_attempts: int = 10

    # Trading
    default_leverage: int = 1
    max_leverage: int = 10
    max_strategies_per_symbol: int = 5
    min_capital_usdt: float = 10.0
    max_capital_usdt: float = 100000.0
    min_step_pct: float = 0.1
    max_step_pct: float = 10.0
    default_step_pct: float = 1.0
    min_range_pct: float = 1.0
    max_range_pct: float = 50.0
    default_range_pct: float = 10.0
    min_tp_pct: float = 0.1
    max_tp_pct: float = 10.0
    default_tp_pct: float = 0.5

    # Monitoring
    enable_metrics: bool = True
    metrics_port: int = 8001
    prometheus_port: int = 8001
    health_check_interval: int = 60

    # Worker Configuration
    worker_concurrency: int = 10
    worker_max_jobs: int = 100
    worker_keep_result: int = 3600

    # Risk Management
    max_total_exposure_usdt: float = 50000.0
    max_orders_per_strategy: int = 100
    order_timeout_seconds: int = 300
    retry_delay_seconds: int = 5

    # Web Interface
    web_host: str = "0.0.0.0"
    web_port: int = 8000
    web_reload: bool = True
    cors_origins: List[str] = Field(
        default=["http://localhost:3000", "http://localhost:8000"]
    )

    # Alerts & Notifications
    alert_webhook_url: Optional[str] = None
    alert_email_enabled: bool = False
    alert_email_smtp_host: Optional[str] = None
    alert_email_smtp_port: int = 587
    alert_email_username: Optional[str] = None
    alert_email_password: Optional[str] = None
    alert_email_from: Optional[str] = None
    alert_email_to: Optional[str] = None

    # Testing
    testing: bool = False
    test_database_url: str = "sqlite:///./test_grid_trader.db"
    mock_exchange: bool = False

    # Database Configuration
    database_pool_size: int = 5
    database_max_overflow: int = 10

    # Redis Configuration
    redis_db: int = 0
    redis_password: Optional[str] = None

    # Security Configuration
    algorithm: str = "HS256"

    @field_validator("database_url")
    @classmethod
    def validate_database_url(cls, v: str) -> str:
        """Validate database URL format"""
        if not v:
            raise ValueError("Database URL cannot be empty")
        
        # Convert relative paths to absolute for SQLite
        if v.startswith("sqlite:///") and not v.startswith("sqlite:////"):
            # Handle relative paths
            db_path = v.replace("sqlite:///", "")
            if not os.path.isabs(db_path):
                abs_path = os.path.abspath(db_path)
                v = f"sqlite:///{abs_path}"
        
        return v

    @field_validator("gate_api_key", "gate_api_secret")
    @classmethod
    def validate_gate_credentials(cls, v: Optional[str], info: Any) -> Optional[str]:
        """Validate Gate.io credentials format"""
        if v and len(v) < 10:
            raise ValueError(f"{info.field_name} must be at least 10 characters long")
        return v

    @field_validator("bingx_api_key", "bingx_secret_key")
    @classmethod
    def validate_bingx_credentials(cls, v: Optional[str], info: Any) -> Optional[str]:
        """Validate BingX credentials format"""
        if v and len(v) < 10:
            raise ValueError(f"{info.field_name} must be at least 10 characters long")
        return v

    model_config = {
        "env_file": ".env",
        "env_file_encoding": "utf-8",
        "case_sensitive": False,
    }


# Global settings instance
settings = Settings()


def get_settings() -> Settings:
    """Get application settings"""
    return settings
