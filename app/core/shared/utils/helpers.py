"""
Utility functions and helpers
"""
import hashlib
import hmac
import time
from datetime import datetime, timezone
from decimal import ROUND_DOWN, Decimal
from typing import Any, Dict, Optional


def round_down_decimal(value: Decimal, precision: int) -> Decimal:
    """Round down decimal to specified precision"""
    if precision == 0:
        return value.quantize(Decimal("1"), rounding=ROUND_DOWN)

    quantizer = Decimal("0." + "0" * (precision - 1) + "1")
    return value.quantize(quantizer, rounding=ROUND_DOWN)


def calculate_quantity(
    allocated_usdt: Decimal,
    price: Decimal,
    qty_precision: int,
    contract_size: Decimal = Decimal("1"),
) -> Decimal:
    """Calculate quantity based on allocated USDT and price"""
    if price <= 0:
        return Decimal("0")

    # Calculate raw quantity
    raw_qty = allocated_usdt / price / contract_size

    # Round down to precision
    return round_down_decimal(raw_qty, qty_precision)


def validate_price_precision(price: Decimal, tick_size: Decimal) -> Decimal:
    """Validate and adjust price to tick size"""
    if tick_size <= 0:
        return price

    # Round to nearest tick
    ticks = (price / tick_size).quantize(Decimal("1"), rounding=ROUND_DOWN)
    return ticks * tick_size


def generate_client_order_id(
    strategy_id: int, level_index: int, order_type: str
) -> str:
    """Generate unique client order ID"""
    timestamp = int(time.time() * 1000)
    return f"grid_{strategy_id}_{level_index}_{order_type}_{timestamp}"


def create_gate_signature(
    method: str,
    url_path: str,
    query_string: str,
    payload: str,
    timestamp: str,
    secret: str,
) -> str:
    """Create Gate.io API signature.

    Args:
        method: HTTP method (e.g. "GET").
        url_path: Endpoint path (e.g. "/api/v4/futures/usdt/contracts").
        query_string: Sorted query string.
        payload: Request body serialized to JSON string.
        timestamp: Current timestamp (seconds).
        secret: API secret.

    Returns:
        Hex-encoded HMAC-SHA512 signature string.
    """
    # Create the string to sign
    string_to_sign = f"{method}\n{url_path}\n{query_string}\n{payload}\n{timestamp}"

    # Create HMAC signature
    signature = hmac.new(
        secret.encode("utf-8"), string_to_sign.encode("utf-8"), hashlib.sha512
    ).hexdigest()

    return signature


def create_bingx_signature(params: Dict[str, Any], secret: str) -> str:
    """Create BingX API signature (HMAC-SHA256 on sorted query string).

    BingX signing rules (swap v2 family):
      - Include timestamp (ms) and recvWindow in params for private endpoints.
      - Sort parameters lexicographically by key.
      - Concatenate as k=v pairs joined by '&'.
      - Sign with HMAC-SHA256 using secret, hex digest.

    Args:
        params: Query parameters to be signed.
        secret: API secret.

    Returns:
        Hex-encoded HMAC-SHA256 signature string.
    """
    items = []
    for k, v in params.items():
        if v is None:
            continue
        items.append((k, str(v)))
    items.sort(key=lambda x: x[0])
    query_string = "&".join([f"{k}={v}" for k, v in items])
    signature = hmac.new(secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()
    return signature


def to_bingx_symbol(symbol: str) -> str:
    """Convert internal symbol format from 'BTC_USDT' to 'BTC-USDT'.

    Args:
        symbol: Symbol in internal format.

    Returns:
        Symbol formatted for BingX endpoints.
    """
    if not symbol:
        return symbol
    return symbol.replace("_", "-").upper()


def from_bingx_symbol(symbol: str) -> str:
    """Convert BingX symbol format from 'BTC-USDT' to 'BTC_USDT'.

    Args:
        symbol: Symbol in BingX format.

    Returns:
        Symbol formatted for internal usage.
    """
    if not symbol:
        return symbol
    return symbol.replace("-", "_").upper()


def get_current_timestamp() -> str:
    """Get current timestamp as string"""
    return str(int(time.time()))


def utc_now() -> datetime:
    """Get current UTC datetime"""
    return datetime.now(timezone.utc)


def format_decimal(value: Decimal, precision: int) -> str:
    """Format decimal to string with specified precision"""
    if precision == 0:
        return str(int(value))

    format_str = f"{{:.{precision}f}}"
    return format_str.format(float(value))


def safe_decimal(value: Any, default: Decimal = Decimal("0")) -> Decimal:
    """Safely convert value to Decimal"""
    if value is None:
        return default

    try:
        return Decimal(str(value))
    except (ValueError, TypeError):
        return default


def calculate_pnl(
    entry_price: Decimal, exit_price: Decimal, quantity: Decimal, side: str = "long"
) -> Decimal:
    """Calculate PnL for a trade"""
    if side.lower() == "long":
        return (exit_price - entry_price) * quantity
    else:  # short
        return (entry_price - exit_price) * quantity


def calculate_percentage_change(old_value: Decimal, new_value: Decimal) -> Decimal:
    """Calculate percentage change between two values"""
    if old_value == 0:
        return Decimal("0")

    return ((new_value - old_value) / old_value) * 100


def validate_symbol_format(symbol: str) -> bool:
    """Validate symbol format (e.g., BTC_USDT)"""
    if not symbol:
        return False

    parts = symbol.split("_")
    return len(parts) == 2 and all(part.isalpha() for part in parts)


def sanitize_string(value: str, max_length: int = 255) -> str:
    """Sanitize string input"""
    if not value:
        return ""

    # Remove control characters and limit length
    sanitized = "".join(char for char in value if ord(char) >= 32)
    return sanitized[:max_length]


class RateLimiter:
    """Simple rate limiter"""

    def __init__(self, max_calls: int, time_window: int):
        self.max_calls = max_calls
        self.time_window = time_window
        self.calls: list[float] = []

    def can_proceed(self) -> bool:
        """Check if call can proceed"""
        now = time.time()

        # Remove old calls outside time window
        self.calls = [
            call_time for call_time in self.calls if now - call_time < self.time_window
        ]

        # Check if under limit
        if len(self.calls) < self.max_calls:
            self.calls.append(now)
            return True

        return False

    def time_until_next_call(self) -> float:
        """Get time until next call is allowed"""
        if not self.calls:
            return 0.0

        oldest_call = min(self.calls)
        return max(0.0, self.time_window - (time.time() - oldest_call))


# -------------------- BingX helpers --------------------

def to_bingx_symbol(symbol: str) -> str:
    """Convert internal symbol format BTC_USDT -> BTC-USDT.

    Args:
        symbol: Internal symbol format, e.g., "BTC_USDT".

    Returns:
        BingX symbol format, e.g., "BTC-USDT".

    Examples:
        >>> to_bingx_symbol("btc_usdt")
        'BTC-USDT'
    """
    return symbol.replace("_", "-").upper()


def from_bingx_symbol(symbol: str) -> str:
    """Convert BingX symbol format BTC-USDT -> BTC_USDT.

    Args:
        symbol: BingX symbol format, e.g., "BTC-USDT".

    Returns:
        Internal symbol format, e.g., "BTC_USDT".

    Examples:
        >>> from_bingx_symbol("BTC-USDT")
        'BTC_USDT'
    """
    return symbol.replace("-", "_").upper()


def create_bingx_signature(params: Dict[str, Any], secret: str) -> str:
    """Create BingX HMAC-SHA256 signature from query params.

    BingX commonly requires:
      - timestamp (ms) and recvWindow in the params
      - query string built from params sorted by key
      - HMAC-SHA256 with API secret, hex digest

    Args:
        params: Query parameters to be signed.
        secret: API secret key.

    Returns:
        Hex-encoded HMAC-SHA256 signature.

    Examples:
        >>> create_bingx_signature({"a":1, "b":2}, "secret")
        '...hex...'
    """
    items = [(k, str(v)) for k, v in params.items() if v is not None]
    items.sort(key=lambda x: x[0])
    query_string = "&".join(f"{k}={v}" for k, v in items)
    signature = hmac.new(secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()
    return signature
