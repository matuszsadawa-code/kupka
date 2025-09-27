# Security Guide

## Overview

Security is paramount in trading applications. This document outlines security measures, best practices, and implementation details for the Grid Futures Trader application.

## Security Architecture

### Defense in Depth

The application implements multiple layers of security:

1. **Network Security** - HTTPS, secure WebSocket connections
2. **Authentication & Authorization** - API key management, session security
3. **Input Validation** - Comprehensive data validation and sanitization
4. **Data Protection** - Encryption at rest and in transit
5. **Monitoring & Logging** - Security event tracking and alerting
6. **Infrastructure Security** - Secure deployment and configuration

### Security Components

```
┌─────────────────────────────────────────────────────────────┐
│                    Security Layers                          │
├─────────────────────────────────────────────────────────────┤
│ Web Application Firewall (WAF)                             │
├─────────────────────────────────────────────────────────────┤
│ Rate Limiting & DDoS Protection                            │
├─────────────────────────────────────────────────────────────┤
│ TLS/SSL Encryption                                         │
├─────────────────────────────────────────────────────────────┤
│ Authentication & Session Management                        │
├─────────────────────────────────────────────────────────────┤
│ Input Validation & Sanitization                           │
├─────────────────────────────────────────────────────────────┤
│ Business Logic Security                                    │
├─────────────────────────────────────────────────────────────┤
│ Data Access Control                                       │
├─────────────────────────────────────────────────────────────┤
│ Audit Logging & Monitoring                                │
└─────────────────────────────────────────────────────────────┘
```

## API Security

### Authentication

#### API Key Management

```python
# app/core/security/api_auth.py
import hmac
import hashlib
import time
from typing import Optional
from fastapi import HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

class APIKeyAuth:
    """API key authentication with HMAC signature verification."""
    
    def __init__(self, secret_key: str):
        self.secret_key = secret_key.encode()
    
    def generate_signature(self, timestamp: str, method: str, path: str, body: str = "") -> str:
        """Generate HMAC signature for request."""
        message = f"{timestamp}{method.upper()}{path}{body}"
        signature = hmac.new(
            self.secret_key,
            message.encode(),
            hashlib.sha256
        ).hexdigest()
        return signature
    
    def verify_signature(
        self,
        signature: str,
        timestamp: str,
        method: str,
        path: str,
        body: str = ""
    ) -> bool:
        """Verify HMAC signature."""
        expected_signature = self.generate_signature(timestamp, method, path, body)
        return hmac.compare_digest(signature, expected_signature)
    
    def verify_timestamp(self, timestamp: str, tolerance: int = 300) -> bool:
        """Verify timestamp is within tolerance (default 5 minutes)."""
        try:
            request_time = int(timestamp)
            current_time = int(time.time())
            return abs(current_time - request_time) <= tolerance
        except (ValueError, TypeError):
            return False

class SecureHTTPBearer(HTTPBearer):
    """Enhanced HTTP Bearer authentication with signature verification."""
    
    def __init__(self, api_auth: APIKeyAuth):
        super().__init__(auto_error=False)
        self.api_auth = api_auth
    
    async def __call__(self, request) -> Optional[HTTPAuthorizationCredentials]:
        credentials = await super().__call__(request)
        
        if not credentials:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing authentication credentials"
            )
        
        # Extract headers
        timestamp = request.headers.get("X-Timestamp")
        signature = request.headers.get("X-Signature")
        
        if not timestamp or not signature:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Missing required headers: X-Timestamp, X-Signature"
            )
        
        # Verify timestamp
        if not self.api_auth.verify_timestamp(timestamp):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Request timestamp is invalid or expired"
            )
        
        # Get request body for signature verification
        body = ""
        if request.method in ["POST", "PUT", "PATCH"]:
            body = await request.body()
            body = body.decode() if body else ""
        
        # Verify signature
        if not self.api_auth.verify_signature(
            signature, timestamp, request.method, str(request.url.path), body
        ):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid signature"
            )
        
        return credentials
```

#### Session Management

```python
# app/core/security/session.py
import secrets
import time
from typing import Dict, Optional, Any
from datetime import datetime, timedelta
import jwt
from cryptography.fernet import Fernet

class SessionManager:
    """Secure session management with JWT and encryption."""
    
    def __init__(self, secret_key: str, session_timeout: int = 3600):
        self.secret_key = secret_key
        self.session_timeout = session_timeout
        self.fernet = Fernet(Fernet.generate_key())
        self._active_sessions: Dict[str, Dict[str, Any]] = {}
    
    def create_session(self, user_id: str, additional_data: Dict[str, Any] = None) -> str:
        """Create a new secure session."""
        session_id = secrets.token_urlsafe(32)
        
        payload = {
            "session_id": session_id,
            "user_id": user_id,
            "created_at": time.time(),
            "expires_at": time.time() + self.session_timeout,
            "data": additional_data or {}
        }
        
        # Create JWT token
        token = jwt.encode(payload, self.secret_key, algorithm="HS256")
        
        # Store session data
        self._active_sessions[session_id] = {
            "user_id": user_id,
            "created_at": datetime.utcnow(),
            "last_activity": datetime.utcnow(),
            "data": additional_data or {}
        }
        
        return token
    
    def validate_session(self, token: str) -> Optional[Dict[str, Any]]:
        """Validate session token and return session data."""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])
            session_id = payload.get("session_id")
            
            if not session_id or session_id not in self._active_sessions:
                return None
            
            # Check expiration
            if time.time() > payload.get("expires_at", 0):
                self.invalidate_session(session_id)
                return None
            
            # Update last activity
            self._active_sessions[session_id]["last_activity"] = datetime.utcnow()
            
            return payload
        
        except jwt.InvalidTokenError:
            return None
    
    def invalidate_session(self, session_id: str) -> None:
        """Invalidate a session."""
        self._active_sessions.pop(session_id, None)
    
    def cleanup_expired_sessions(self) -> None:
        """Remove expired sessions."""
        current_time = datetime.utcnow()
        expired_sessions = [
            session_id for session_id, data in self._active_sessions.items()
            if current_time - data["last_activity"] > timedelta(seconds=self.session_timeout)
        ]
        
        for session_id in expired_sessions:
            self.invalidate_session(session_id)
```

### Rate Limiting

```python
# app/core/security/rate_limiting.py
import time
from typing import Dict, Tuple
from collections import defaultdict, deque
import asyncio
from fastapi import HTTPException, status, Request

class RateLimiter:
    """Token bucket rate limiter with sliding window."""
    
    def __init__(self, max_requests: int, window_seconds: int):
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._buckets: Dict[str, deque] = defaultdict(deque)
        self._lock = asyncio.Lock()
    
    async def is_allowed(self, identifier: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is allowed and return rate limit info."""
        async with self._lock:
            current_time = time.time()
            bucket = self._buckets[identifier]
            
            # Remove old requests outside the window
            while bucket and bucket[0] <= current_time - self.window_seconds:
                bucket.popleft()
            
            # Check if limit exceeded
            if len(bucket) >= self.max_requests:
                return False, {
                    "limit": self.max_requests,
                    "remaining": 0,
                    "reset_time": bucket[0] + self.window_seconds,
                    "retry_after": bucket[0] + self.window_seconds - current_time
                }
            
            # Add current request
            bucket.append(current_time)
            
            return True, {
                "limit": self.max_requests,
                "remaining": self.max_requests - len(bucket),
                "reset_time": current_time + self.window_seconds,
                "retry_after": 0
            }

class AdaptiveRateLimiter:
    """Adaptive rate limiter that adjusts based on system load."""
    
    def __init__(self, base_limit: int, window_seconds: int):
        self.base_limit = base_limit
        self.window_seconds = window_seconds
        self.current_limit = base_limit
        self._system_load = 0.0
        self._rate_limiter = RateLimiter(base_limit, window_seconds)
    
    def update_system_load(self, load: float) -> None:
        """Update system load (0.0 to 1.0)."""
        self._system_load = max(0.0, min(1.0, load))
        
        # Adjust rate limit based on system load
        if load > 0.8:
            self.current_limit = int(self.base_limit * 0.5)
        elif load > 0.6:
            self.current_limit = int(self.base_limit * 0.7)
        else:
            self.current_limit = self.base_limit
        
        # Update rate limiter
        self._rate_limiter.max_requests = self.current_limit
    
    async def is_allowed(self, identifier: str) -> Tuple[bool, Dict[str, Any]]:
        """Check if request is allowed with adaptive limiting."""
        return await self._rate_limiter.is_allowed(identifier)

# Rate limiting middleware
async def rate_limit_middleware(request: Request, call_next):
    """Rate limiting middleware for FastAPI."""
    # Get client identifier (IP address or API key)
    client_ip = request.client.host
    api_key = request.headers.get("Authorization", "").replace("Bearer ", "")
    identifier = api_key if api_key else client_ip
    
    # Apply rate limiting
    rate_limiter = request.app.state.rate_limiter
    allowed, info = await rate_limiter.is_allowed(identifier)
    
    if not allowed:
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Rate limit exceeded",
            headers={
                "X-RateLimit-Limit": str(info["limit"]),
                "X-RateLimit-Remaining": str(info["remaining"]),
                "X-RateLimit-Reset": str(int(info["reset_time"])),
                "Retry-After": str(int(info["retry_after"]))
            }
        )
    
    # Add rate limit headers to response
    response = await call_next(request)
    response.headers["X-RateLimit-Limit"] = str(info["limit"])
    response.headers["X-RateLimit-Remaining"] = str(info["remaining"])
    response.headers["X-RateLimit-Reset"] = str(int(info["reset_time"]))
    
    return response
```

## Input Validation & Sanitization

### Data Validation

```python
# app/core/security/validation.py
import re
from typing import Any, Dict, List, Optional
from decimal import Decimal, InvalidOperation
from pydantic import BaseModel, validator, Field
from fastapi import HTTPException, status

class SecurityValidator:
    """Security-focused input validation."""
    
    # Regex patterns for validation
    PATTERNS = {
        "symbol": re.compile(r"^[A-Z]{2,10}_[A-Z]{2,10}$"),
        "order_id": re.compile(r"^[a-zA-Z0-9_-]{1,64}$"),
        "api_key": re.compile(r"^[a-zA-Z0-9]{20,128}$"),
        "safe_string": re.compile(r"^[a-zA-Z0-9\s\-_.]{1,255}$"),
        "numeric_string": re.compile(r"^\d+(\.\d+)?$")
    }
    
    @classmethod
    def validate_symbol(cls, symbol: str) -> str:
        """Validate trading symbol format."""
        if not cls.PATTERNS["symbol"].match(symbol):
            raise ValueError("Invalid symbol format")
        return symbol.upper()
    
    @classmethod
    def validate_decimal(cls, value: Any, min_value: Decimal = None, max_value: Decimal = None) -> Decimal:
        """Validate and convert to Decimal with range checking."""
        try:
            decimal_value = Decimal(str(value))
        except (InvalidOperation, ValueError):
            raise ValueError("Invalid decimal value")
        
        if min_value is not None and decimal_value < min_value:
            raise ValueError(f"Value must be at least {min_value}")
        
        if max_value is not None and decimal_value > max_value:
            raise ValueError(f"Value must be at most {max_value}")
        
        return decimal_value
    
    @classmethod
    def validate_percentage(cls, value: Any) -> Decimal:
        """Validate percentage value (0-100)."""
        return cls.validate_decimal(value, Decimal("0"), Decimal("100"))
    
    @classmethod
    def sanitize_string(cls, value: str, max_length: int = 255) -> str:
        """Sanitize string input."""
        if not isinstance(value, str):
            raise ValueError("Value must be a string")
        
        # Remove potentially dangerous characters
        sanitized = re.sub(r'[<>"\';\\]', '', value)
        
        # Limit length
        if len(sanitized) > max_length:
            sanitized = sanitized[:max_length]
        
        return sanitized.strip()
    
    @classmethod
    def validate_order_side(cls, side: str) -> str:
        """Validate order side."""
        valid_sides = ["buy", "sell"]
        side_lower = side.lower()
        if side_lower not in valid_sides:
            raise ValueError(f"Invalid order side. Must be one of: {valid_sides}")
        return side_lower
    
    @classmethod
    def validate_order_type(cls, order_type: str) -> str:
        """Validate order type."""
        valid_types = ["limit", "market", "stop", "stop_limit"]
        type_lower = order_type.lower()
        if type_lower not in valid_types:
            raise ValueError(f"Invalid order type. Must be one of: {valid_types}")
        return type_lower

class SecureStrategyCreate(BaseModel):
    """Secure strategy creation model with comprehensive validation."""
    
    name: str = Field(..., min_length=1, max_length=100)
    symbol: str = Field(..., min_length=5, max_length=20)
    peak_price: Decimal = Field(..., gt=0, le=Decimal("1000000"))
    capital_usdt: Decimal = Field(..., gt=0, le=Decimal("1000000"))
    step_pct: Decimal = Field(..., gt=0, le=Decimal("50"))
    range_pct: Decimal = Field(..., gt=0, le=Decimal("90"))
    tp_pct: Decimal = Field(..., gt=0, le=Decimal("20"))
    leverage: int = Field(1, ge=1, le=20)
    notes: Optional[str] = Field(None, max_length=1000)
    
    @validator('name')
    def validate_name(cls, v):
        return SecurityValidator.sanitize_string(v, 100)
    
    @validator('symbol')
    def validate_symbol(cls, v):
        return SecurityValidator.validate_symbol(v)
    
    @validator('peak_price', 'capital_usdt')
    def validate_positive_decimal(cls, v):
        return SecurityValidator.validate_decimal(v, Decimal("0.01"))
    
    @validator('step_pct', 'range_pct', 'tp_pct')
    def validate_percentage(cls, v):
        return SecurityValidator.validate_percentage(v)
    
    @validator('notes')
    def validate_notes(cls, v):
        if v is not None:
            return SecurityValidator.sanitize_string(v, 1000)
        return v
    
    @validator('range_pct')
    def validate_range_step_relationship(cls, v, values):
        if 'step_pct' in values:
            step_pct = values['step_pct']
            if v < step_pct:
                raise ValueError('Range percentage must be greater than step percentage')
            if v % step_pct != 0:
                raise ValueError('Range percentage must be a multiple of step percentage')
        return v
```

### SQL Injection Prevention

```python
# app/core/security/sql_protection.py
import re
from typing import Any, Dict, List
from sqlalchemy import text
from sqlalchemy.orm import Session

class SQLInjectionProtector:
    """Protection against SQL injection attacks."""
    
    # Dangerous SQL keywords and patterns
    DANGEROUS_PATTERNS = [
        r'\b(union|select|insert|update|delete|drop|create|alter|exec|execute)\b',
        r'[;\'"\\]',
        r'--',
        r'/\*.*\*/',
        r'\bor\s+\d+\s*=\s*\d+',
        r'\band\s+\d+\s*=\s*\d+',
        r'\bxp_cmdshell\b',
        r'\bsp_executesql\b'
    ]
    
    @classmethod
    def is_safe_input(cls, value: str) -> bool:
        """Check if input is safe from SQL injection."""
        if not isinstance(value, str):
            return True
        
        value_lower = value.lower()
        
        for pattern in cls.DANGEROUS_PATTERNS:
            if re.search(pattern, value_lower, re.IGNORECASE):
                return False
        
        return True
    
    @classmethod
    def sanitize_for_like(cls, value: str) -> str:
        """Sanitize value for LIKE queries."""
        # Escape special LIKE characters
        value = value.replace('%', '\\%')
        value = value.replace('_', '\\_')
        value = value.replace('[', '\\[')
        return value
    
    @classmethod
    def validate_column_name(cls, column_name: str, allowed_columns: List[str]) -> str:
        """Validate column name against whitelist."""
        if column_name not in allowed_columns:
            raise ValueError(f"Invalid column name: {column_name}")
        return column_name
    
    @classmethod
    def validate_order_by(cls, order_by: str, allowed_columns: List[str]) -> str:
        """Validate ORDER BY clause."""
        # Parse order by (column ASC/DESC)
        parts = order_by.strip().split()
        if len(parts) > 2:
            raise ValueError("Invalid ORDER BY clause")
        
        column = parts[0]
        direction = parts[1].upper() if len(parts) == 2 else "ASC"
        
        if direction not in ["ASC", "DESC"]:
            raise ValueError("Invalid sort direction")
        
        cls.validate_column_name(column, allowed_columns)
        
        return f"{column} {direction}"

# Safe query builder
class SafeQueryBuilder:
    """Build safe SQL queries with parameter binding."""
    
    def __init__(self, session: Session):
        self.session = session
    
    def safe_select(
        self,
        table: str,
        columns: List[str],
        where_conditions: Dict[str, Any] = None,
        order_by: str = None,
        limit: int = None
    ):
        """Build safe SELECT query."""
        # Validate table and column names (whitelist approach)
        allowed_tables = ["strategies", "grid_orders", "fills", "events"]
        if table not in allowed_tables:
            raise ValueError(f"Invalid table name: {table}")
        
        allowed_columns = {
            "strategies": ["id", "name", "symbol", "status", "created_at"],
            "grid_orders": ["id", "strategy_id", "level_index", "level_price"],
            "fills": ["id", "order_id", "price", "qty", "timestamp"],
            "events": ["id", "type", "message", "timestamp"]
        }
        
        for column in columns:
            SQLInjectionProtector.validate_column_name(column, allowed_columns[table])
        
        # Build query
        query = f"SELECT {', '.join(columns)} FROM {table}"
        params = {}
        
        # Add WHERE conditions
        if where_conditions:
            conditions = []
            for key, value in where_conditions.items():
                SQLInjectionProtector.validate_column_name(key, allowed_columns[table])
                conditions.append(f"{key} = :{key}")
                params[key] = value
            
            if conditions:
                query += f" WHERE {' AND '.join(conditions)}"
        
        # Add ORDER BY
        if order_by:
            safe_order_by = SQLInjectionProtector.validate_order_by(order_by, allowed_columns[table])
            query += f" ORDER BY {safe_order_by}"
        
        # Add LIMIT
        if limit:
            if not isinstance(limit, int) or limit <= 0:
                raise ValueError("Invalid limit value")
            query += f" LIMIT {limit}"
        
        return self.session.execute(text(query), params)
```

## Data Protection

### Encryption

```python
# app/core/security/encryption.py
import os
import base64
from typing import Union, Optional
from cryptography.fernet import Fernet
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC
import secrets

class DataEncryption:
    """Data encryption and decryption utilities."""
    
    def __init__(self, password: str, salt: Optional[bytes] = None):
        if salt is None:
            salt = os.urandom(16)
        
        self.salt = salt
        
        # Derive key from password
        kdf = PBKDF2HMAC(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        self.fernet = Fernet(key)
    
    def encrypt(self, data: Union[str, bytes]) -> str:
        """Encrypt data and return base64 encoded string."""
        if isinstance(data, str):
            data = data.encode()
        
        encrypted = self.fernet.encrypt(data)
        return base64.urlsafe_b64encode(encrypted).decode()
    
    def decrypt(self, encrypted_data: str) -> str:
        """Decrypt base64 encoded string and return original data."""
        encrypted_bytes = base64.urlsafe_b64decode(encrypted_data.encode())
        decrypted = self.fernet.decrypt(encrypted_bytes)
        return decrypted.decode()
    
    def encrypt_dict(self, data: dict, fields_to_encrypt: list) -> dict:
        """Encrypt specific fields in a dictionary."""
        encrypted_data = data.copy()
        
        for field in fields_to_encrypt:
            if field in encrypted_data and encrypted_data[field] is not None:
                encrypted_data[field] = self.encrypt(str(encrypted_data[field]))
        
        return encrypted_data
    
    def decrypt_dict(self, data: dict, fields_to_decrypt: list) -> dict:
        """Decrypt specific fields in a dictionary."""
        decrypted_data = data.copy()
        
        for field in fields_to_decrypt:
            if field in decrypted_data and decrypted_data[field] is not None:
                try:
                    decrypted_data[field] = self.decrypt(decrypted_data[field])
                except Exception:
                    # Field might not be encrypted
                    pass
        
        return decrypted_data

class APIKeyManager:
    """Secure API key management."""
    
    def __init__(self, encryption_key: str):
        self.encryption = DataEncryption(encryption_key)
    
    def store_api_credentials(self, api_key: str, api_secret: str) -> dict:
        """Store API credentials securely."""
        return {
            "api_key": self.encryption.encrypt(api_key),
            "api_secret": self.encryption.encrypt(api_secret),
            "created_at": time.time()
        }
    
    def retrieve_api_credentials(self, stored_credentials: dict) -> dict:
        """Retrieve and decrypt API credentials."""
        return {
            "api_key": self.encryption.decrypt(stored_credentials["api_key"]),
            "api_secret": self.encryption.decrypt(stored_credentials["api_secret"])
        }
    
    def rotate_encryption_key(self, old_key: str, new_key: str, stored_credentials: dict) -> dict:
        """Rotate encryption key for stored credentials."""
        # Decrypt with old key
        old_encryption = DataEncryption(old_key)
        api_key = old_encryption.decrypt(stored_credentials["api_key"])
        api_secret = old_encryption.decrypt(stored_credentials["api_secret"])
        
        # Encrypt with new key
        new_encryption = DataEncryption(new_key)
        return {
            "api_key": new_encryption.encrypt(api_key),
            "api_secret": new_encryption.encrypt(api_secret),
            "created_at": time.time()
        }
```

### Secure Configuration

```python
# app/core/security/config.py
import os
from typing import Dict, Any, Optional
from pathlib import Path
import json

class SecureConfig:
    """Secure configuration management."""
    
    def __init__(self, config_file: str = "config/secure.json"):
        self.config_file = Path(config_file)
        self.encryption = DataEncryption(os.getenv("CONFIG_ENCRYPTION_KEY", "default-key"))
        self._config: Dict[str, Any] = {}
        self._load_config()
    
    def _load_config(self) -> None:
        """Load and decrypt configuration."""
        if self.config_file.exists():
            with open(self.config_file, 'r') as f:
                encrypted_config = json.load(f)
            
            # Decrypt sensitive fields
            sensitive_fields = ["api_keys", "secrets", "passwords"]
            self._config = self.encryption.decrypt_dict(encrypted_config, sensitive_fields)
        else:
            self._config = {}
    
    def _save_config(self) -> None:
        """Encrypt and save configuration."""
        # Encrypt sensitive fields
        sensitive_fields = ["api_keys", "secrets", "passwords"]
        encrypted_config = self.encryption.encrypt_dict(self._config, sensitive_fields)
        
        # Ensure directory exists
        self.config_file.parent.mkdir(parents=True, exist_ok=True)
        
        with open(self.config_file, 'w') as f:
            json.dump(encrypted_config, f, indent=2)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get configuration value."""
        return self._config.get(key, default)
    
    def set(self, key: str, value: Any) -> None:
        """Set configuration value."""
        self._config[key] = value
        self._save_config()
    
    def get_api_credentials(self, exchange: str) -> Optional[Dict[str, str]]:
        """Get API credentials for exchange."""
        api_keys = self._config.get("api_keys", {})
        return api_keys.get(exchange)
    
    def set_api_credentials(self, exchange: str, api_key: str, api_secret: str) -> None:
        """Set API credentials for exchange."""
        if "api_keys" not in self._config:
            self._config["api_keys"] = {}
        
        self._config["api_keys"][exchange] = {
            "api_key": api_key,
            "api_secret": api_secret
        }
        self._save_config()
```

## Security Monitoring

### Audit Logging

```python
# app/core/security/audit.py
import time
import json
from typing import Dict, Any, Optional
from enum import Enum
from dataclasses import dataclass, asdict
from app.infrastructure.persistence.models.audit import AuditLog

class AuditEventType(str, Enum):
    LOGIN = "login"
    LOGOUT = "logout"
    API_ACCESS = "api_access"
    STRATEGY_CREATE = "strategy_create"
    STRATEGY_UPDATE = "strategy_update"
    STRATEGY_DELETE = "strategy_delete"
    ORDER_PLACE = "order_place"
    ORDER_CANCEL = "order_cancel"
    CONFIG_CHANGE = "config_change"
    SECURITY_VIOLATION = "security_violation"
    RATE_LIMIT_EXCEEDED = "rate_limit_exceeded"

class AuditSeverity(str, Enum):
    LOW = "low"
    MEDIUM = "medium"
    HIGH = "high"
    CRITICAL = "critical"

@dataclass
class AuditEvent:
    event_type: AuditEventType
    severity: AuditSeverity
    user_id: Optional[str]
    ip_address: str
    user_agent: Optional[str]
    resource: Optional[str]
    action: str
    details: Dict[str, Any]
    timestamp: float
    session_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        return asdict(self)

class SecurityAuditor:
    """Security event auditing and monitoring."""
    
    def __init__(self, db_session):
        self.db_session = db_session
    
    async def log_event(self, event: AuditEvent) -> None:
        """Log security event to database."""
        audit_log = AuditLog(
            event_type=event.event_type.value,
            severity=event.severity.value,
            user_id=event.user_id,
            ip_address=event.ip_address,
            user_agent=event.user_agent,
            resource=event.resource,
            action=event.action,
            details=json.dumps(event.details),
            timestamp=event.timestamp,
            session_id=event.session_id
        )
        
        self.db_session.add(audit_log)
        await self.db_session.commit()
    
    async def log_security_violation(
        self,
        violation_type: str,
        ip_address: str,
        details: Dict[str, Any],
        user_id: Optional[str] = None
    ) -> None:
        """Log security violation."""
        event = AuditEvent(
            event_type=AuditEventType.SECURITY_VIOLATION,
            severity=AuditSeverity.HIGH,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=None,
            resource=None,
            action=violation_type,
            details=details,
            timestamp=time.time()
        )
        
        await self.log_event(event)
    
    async def log_api_access(
        self,
        endpoint: str,
        method: str,
        ip_address: str,
        user_agent: str,
        user_id: Optional[str] = None,
        response_status: int = 200
    ) -> None:
        """Log API access."""
        severity = AuditSeverity.LOW
        if response_status >= 400:
            severity = AuditSeverity.MEDIUM
        if response_status >= 500:
            severity = AuditSeverity.HIGH
        
        event = AuditEvent(
            event_type=AuditEventType.API_ACCESS,
            severity=severity,
            user_id=user_id,
            ip_address=ip_address,
            user_agent=user_agent,
            resource=endpoint,
            action=method,
            details={"response_status": response_status},
            timestamp=time.time()
        )
        
        await self.log_event(event)
    
    async def get_security_events(
        self,
        start_time: float,
        end_time: float,
        event_types: Optional[List[AuditEventType]] = None,
        severity: Optional[AuditSeverity] = None
    ) -> List[AuditLog]:
        """Get security events within time range."""
        query = self.db_session.query(AuditLog).filter(
            AuditLog.timestamp >= start_time,
            AuditLog.timestamp <= end_time
        )
        
        if event_types:
            query = query.filter(AuditLog.event_type.in_([et.value for et in event_types]))
        
        if severity:
            query = query.filter(AuditLog.severity == severity.value)
        
        return await query.all()
```

### Intrusion Detection

```python
# app/core/security/intrusion_detection.py
import time
from typing import Dict, List, Set
from collections import defaultdict, deque
from dataclasses import dataclass
import asyncio

@dataclass
class SecurityThreat:
    threat_type: str
    severity: str
    source_ip: str
    description: str
    timestamp: float
    evidence: Dict[str, Any]

class IntrusionDetectionSystem:
    """Real-time intrusion detection and prevention."""
    
    def __init__(self):
        self.failed_logins: Dict[str, deque] = defaultdict(deque)
        self.suspicious_ips: Set[str] = set()
        self.blocked_ips: Set[str] = set()
        self.request_patterns: Dict[str, deque] = defaultdict(deque)
        self.threats: List[SecurityThreat] = []
        
        # Thresholds
        self.max_failed_logins = 5
        self.failed_login_window = 300  # 5 minutes
        self.max_requests_per_minute = 60
        self.suspicious_patterns = [
            r'\.\./',  # Directory traversal
            r'<script',  # XSS attempts
            r'union.*select',  # SQL injection
            r'exec\(',  # Code execution
        ]
    
    async def analyze_request(self, ip_address: str, endpoint: str, user_agent: str) -> bool:
        """Analyze incoming request for threats."""
        current_time = time.time()
        
        # Check if IP is blocked
        if ip_address in self.blocked_ips:
            return False
        
        # Analyze request patterns
        await self._analyze_request_frequency(ip_address, current_time)
        await self._analyze_suspicious_patterns(ip_address, endpoint, user_agent)
        
        return ip_address not in self.blocked_ips
    
    async def record_failed_login(self, ip_address: str, username: str = None) -> None:
        """Record failed login attempt."""
        current_time = time.time()
        
        # Clean old entries
        while (self.failed_logins[ip_address] and 
               self.failed_logins[ip_address][0] < current_time - self.failed_login_window):
            self.failed_logins[ip_address].popleft()
        
        # Add current attempt
        self.failed_logins[ip_address].append(current_time)
        
        # Check threshold
        if len(self.failed_logins[ip_address]) >= self.max_failed_logins:
            await self._block_ip(ip_address, "Excessive failed login attempts")
    
    async def _analyze_request_frequency(self, ip_address: str, current_time: float) -> None:
        """Analyze request frequency for rate limiting violations."""
        # Clean old requests
        while (self.request_patterns[ip_address] and 
               self.request_patterns[ip_address][0] < current_time - 60):
            self.request_patterns[ip_address].popleft()
        
        # Add current request
        self.request_patterns[ip_address].append(current_time)
        
        # Check frequency
        if len(self.request_patterns[ip_address]) > self.max_requests_per_minute:
            await self._flag_suspicious_ip(ip_address, "High request frequency")
    
    async def _analyze_suspicious_patterns(self, ip_address: str, endpoint: str, user_agent: str) -> None:
        """Analyze request for suspicious patterns."""
        suspicious_indicators = []
        
        # Check endpoint for malicious patterns
        for pattern in self.suspicious_patterns:
            if re.search(pattern, endpoint, re.IGNORECASE):
                suspicious_indicators.append(f"Suspicious pattern in endpoint: {pattern}")
        
        # Check user agent
        if not user_agent or len(user_agent) < 10:
            suspicious_indicators.append("Missing or suspicious user agent")
        
        # Check for common attack tools
        attack_tools = ['sqlmap', 'nikto', 'nmap', 'burp', 'metasploit']
        if any(tool in user_agent.lower() for tool in attack_tools):
            suspicious_indicators.append("Attack tool detected in user agent")
        
        if suspicious_indicators:
            await self._flag_suspicious_ip(ip_address, "; ".join(suspicious_indicators))
    
    async def _flag_suspicious_ip(self, ip_address: str, reason: str) -> None:
        """Flag IP as suspicious."""
        self.suspicious_ips.add(ip_address)
        
        threat = SecurityThreat(
            threat_type="suspicious_activity",
            severity="medium",
            source_ip=ip_address,
            description=reason,
            timestamp=time.time(),
            evidence={"reason": reason}
        )
        
        self.threats.append(threat)
        
        # Auto-block after multiple suspicious activities
        suspicious_count = sum(1 for t in self.threats 
                             if t.source_ip == ip_address and 
                             t.timestamp > time.time() - 3600)  # Last hour
        
        if suspicious_count >= 3:
            await self._block_ip(ip_address, "Multiple suspicious activities")
    
    async def _block_ip(self, ip_address: str, reason: str) -> None:
        """Block IP address."""
        self.blocked_ips.add(ip_address)
        
        threat = SecurityThreat(
            threat_type="ip_blocked",
            severity="high",
            source_ip=ip_address,
            description=f"IP blocked: {reason}",
            timestamp=time.time(),
            evidence={"reason": reason}
        )
        
        self.threats.append(threat)
        
        # Log to audit system
        # await audit_logger.log_security_violation("ip_blocked", ip_address, {"reason": reason})
    
    async def unblock_ip(self, ip_address: str) -> None:
        """Manually unblock IP address."""
        self.blocked_ips.discard(ip_address)
        self.suspicious_ips.discard(ip_address)
        self.failed_logins.pop(ip_address, None)
        self.request_patterns.pop(ip_address, None)
    
    def get_threats(self, since: float = None) -> List[SecurityThreat]:
        """Get security threats since timestamp."""
        if since is None:
            return self.threats
        
        return [t for t in self.threats if t.timestamp >= since]
    
    def get_blocked_ips(self) -> Set[str]:
        """Get list of blocked IP addresses."""
        return self.blocked_ips.copy()
```

## Security Best Practices

### Deployment Security

1. **Use HTTPS everywhere**
   - TLS 1.2+ only
   - Strong cipher suites
   - HSTS headers
   - Certificate pinning

2. **Secure headers**
   ```python
   # Security headers middleware
   async def security_headers_middleware(request: Request, call_next):
       response = await call_next(request)
       
       response.headers["X-Content-Type-Options"] = "nosniff"
       response.headers["X-Frame-Options"] = "DENY"
       response.headers["X-XSS-Protection"] = "1; mode=block"
       response.headers["Strict-Transport-Security"] = "max-age=31536000; includeSubDomains"
       response.headers["Content-Security-Policy"] = "default-src 'self'"
       response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
       
       return response
   ```

3. **Environment isolation**
   - Separate dev/staging/production
   - Different API keys per environment
   - Network segmentation
   - Principle of least privilege

### API Security Checklist

- [ ] Authentication implemented (API keys + HMAC)
- [ ] Authorization checks on all endpoints
- [ ] Input validation and sanitization
- [ ] Rate limiting configured
- [ ] CORS properly configured
- [ ] Security headers added
- [ ] Audit logging enabled
- [ ] Error handling doesn't leak information
- [ ] Sensitive data encrypted
- [ ] API versioning implemented

### Database Security

1. **Access control**
   - Dedicated database user with minimal privileges
   - No direct database access from application
   - Connection pooling with authentication

2. **Data protection**
   - Encrypt sensitive data at rest
   - Use parameterized queries
   - Regular security updates
   - Database activity monitoring

3. **Backup security**
   - Encrypted backups
   - Secure backup storage
   - Regular restore testing
   - Access logging for backups

### Infrastructure Security

1. **Server hardening**
   - Minimal OS installation
   - Regular security updates
   - Firewall configuration
   - Intrusion detection system

2. **Container security**
   - Use official base images
   - Scan for vulnerabilities
   - Run as non-root user
   - Limit container capabilities

3. **Network security**
   - VPC/private networks
   - Security groups/firewalls
   - VPN for admin access
   - Network monitoring

## Incident Response

### Security Incident Playbook

1. **Detection**
   - Monitor security alerts
   - Automated threat detection
   - User reports
   - External notifications

2. **Assessment**
   - Determine incident severity
   - Identify affected systems
   - Assess potential impact
   - Document findings

3. **Containment**
   - Isolate affected systems
   - Block malicious IPs
   - Revoke compromised credentials
   - Preserve evidence

4. **Eradication**
   - Remove malware/threats
   - Patch vulnerabilities
   - Update security controls
   - Strengthen defenses

5. **Recovery**
   - Restore systems from clean backups
   - Verify system integrity
   - Monitor for reinfection
   - Gradual service restoration

6. **Lessons Learned**
   - Document incident details
   - Analyze root causes
   - Update procedures
   - Improve security controls

### Emergency Contacts

```python
# app/core/security/emergency.py
class EmergencyResponse:
    """Emergency response procedures."""
    
    CONTACTS = {
        "security_team": "security@company.com",
        "incident_response": "+1-555-SECURITY",
        "legal": "legal@company.com",
        "management": "management@company.com"
    }
    
    @classmethod
    async def trigger_emergency_shutdown(cls, reason: str) -> None:
        """Trigger emergency system shutdown."""
        # Stop all trading activities
        # Disconnect from exchanges
        # Alert security team
        # Log incident
        pass
    
    @classmethod
    async def notify_security_team(cls, incident_type: str, details: dict) -> None:
        """Notify security team of incident."""
        # Send alerts via multiple channels
        # Email, SMS, Slack, etc.
        pass
```

## Compliance and Regulations

### Data Privacy (GDPR/CCPA)

1. **Data minimization**
   - Collect only necessary data
   - Regular data purging
   - Anonymization where possible

2. **User rights**
   - Data access requests
   - Data deletion requests
   - Data portability
   - Consent management

3. **Data protection**
   - Encryption in transit and at rest
   - Access controls
   - Audit trails
   - Breach notification procedures

### Financial Regulations

1. **KYC/AML compliance**
   - User identity verification
   - Transaction monitoring
   - Suspicious activity reporting
   - Record keeping requirements

2. **Risk management**
   - Position limits
   - Risk disclosures
   - Client suitability assessments
   - Regulatory reporting

## Security Testing

### Penetration Testing

1. **Regular security assessments**
2. **Vulnerability scanning**
3. **Code security reviews**
4. **Social engineering tests**
5. **Physical security assessments**

### Security Metrics

1. **Key Performance Indicators**
   - Mean time to detect (MTTD)
   - Mean time to respond (MTTR)
   - Number of security incidents
   - Vulnerability remediation time
   - Security training completion rates

2. **Monitoring and Alerting**
   - Real-time threat detection
   - Automated incident response
   - Security dashboard
   - Regular security reports

This comprehensive security guide provides the foundation for building and maintaining a secure trading application. Regular reviews and updates of security measures are essential to address evolving threats and maintain the highest level of protection.