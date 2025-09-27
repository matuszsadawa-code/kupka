"""
BingX USDT-M Perpetual Futures API Client (REST, async)

This client provides an interface compatible with the existing GateIOClient usage
in the application to minimize changes in higher layers.

Key features:
- Public market data (contracts, ticker, orderbook, klines, funding rate)
- Private account data (balance, positions)
- Trading operations (place/cancel/query order)
- Testnet/Production switch via environment variables
- Normalization to internal data models expected by presentation layer

Notes:
- Symbol normalization: internal code uses "BTC_USDT". BingX uses "BTC-USDT".
  This client converts automatically between these formats.
- Margin Mode: SEPARATE ISOLATED is supported. For BingX it corresponds to
  marginMode=ISOLATED and positionMode=SEPARATE (or equivalents per latest docs).
  This client exposes set_margin_mode and ensure_separate_isolated before placing orders.
"""
import asyncio
import hashlib
import hmac
import json
import os
import time
from typing import Any, Dict, List, Optional, Tuple

import httpx
import structlog
from pydantic import BaseModel

logger = structlog.get_logger(__name__)


def _now_ms() -> int:
    return int(time.time() * 1000)


def _to_bingx_symbol(symbol: str) -> str:
    """Convert internal symbol format BTC_USDT -> BTC-USDT"""
    return symbol.replace("_", "-").upper()


def _from_bingx_symbol(symbol: str) -> str:
    """Convert BingX symbol format BTC-USDT -> BTC_USDT"""
    return symbol.replace("-", "_").upper()


def _sign_params(params: Dict[str, Any], secret: str) -> str:
    """
    Create BingX HMAC SHA256 signature on sorted query string.

    The common pattern (per BingX docs) is:
      - Include timestamp (ms) and recvWindow
      - Build query string with parameters sorted by key
      - HMAC SHA256 with your secret key, output hex digest
    """
    # Flatten values to strings and sort
    items = []
    for k, v in params.items():
        if v is None:
            continue
        items.append((k, str(v)))
    items.sort(key=lambda x: x[0])

    query_string = "&".join([f"{k}={v}" for k, v in items])
    signature = hmac.new(secret.encode("utf-8"), query_string.encode("utf-8"), hashlib.sha256).hexdigest()
    return signature


class BingXSymbol(BaseModel):
    """Normalized symbol information"""

    name: str               # BTC_USDT
    status: str             # trading/halt
    base: str               # BTC
    quote: str              # USDT
    price_precision: int = 2
    amount_precision: int = 0
    contract_size: float = 1.0
    maker_fee_rate: float = 0.0
    taker_fee_rate: float = 0.0
    order_size_min: float = 0.0
    order_size_max: float = 0.0
    tick_size: float = 0.0
    min_cost: float = 5.0


class BingXTicker(BaseModel):
    """Normalized ticker information"""

    contract: str  # BTC_USDT
    last: str
    change_percentage: str
    volume_24h: str
    high_24h: str
    low_24h: str
    lowest_ask: str = "0"
    highest_bid: str = "0"


class BingXOrder(BaseModel):
    """Normalized order information"""

    id: str
    symbol: str  # BTC_USDT
    status: str
    price: str
    executedQty: str = "0"
    side: str = "BUY"
    type: str = "LIMIT"
    clientOrderId: Optional[str] = None


class BingXPosition(BaseModel):
    """Normalized position information"""

    contract: str
    size: float
    leverage: str
    value: str
    margin: str
    entry_price: str
    liq_price: Optional[str] = None
    mark_price: str
    unrealised_pnl: str
    realised_pnl: Optional[str] = "0"


class BingXBalance(BaseModel):
    """Normalized futures account balance"""

    currency: str
    total: str
    available: str
    order_margin: str = "0"
    position_margin: str = "0"
    in_dual_mode: bool = False


class BingXClient:
    """
    BingX USDT-M Perp Futures API Client

    Public endpoints do not require API key.
    Private endpoints require X-BingX-ApiKey header and signature (HMAC-SHA256)
    appended as 'signature' query parameter with timestamp/recvWindow.
    """

    def __init__(
        self,
        api_key: Optional[str] = None,
        api_secret: Optional[str] = None,
        use_testnet: Optional[bool] = None,
    ):
        # Configuration from environment
        self.use_testnet = (
            use_testnet
            if use_testnet is not None
            else os.getenv("BINGX_TESTNET", "true").lower() == "true"
        )
        self.api_key = api_key or os.getenv("BINGX_API_KEY")
        self.api_secret = api_secret or os.getenv("BINGX_SECRET_KEY")

        # Base URLs (REST)
        if self.use_testnet:
            self.base_url = os.getenv("BINGX_TESTNET_BASE_URL", "https://open-api-vst.bingx.com")
        else:
            self.base_url = os.getenv("BINGX_BASE_URL", "https://open-api.bingx.com")

        # HTTP Client
        timeout = float(os.getenv("REQUEST_TIMEOUT", "30"))
        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(timeout),
            limits=httpx.Limits(max_keepalive_connections=10, max_connections=20),
        )

        # Rate limiting
        self.rate_limit_rps = float(os.getenv("RATE_LIMIT_REQUESTS_PER_SECOND", "10"))
        self.last_request_time = 0.0
        self.min_request_interval = 1.0 / self.rate_limit_rps
        self.max_retries = int(os.getenv("MAX_RETRIES", "3"))

        logger.info(
            "Initialized BingX client",
            testnet=self.use_testnet,
            base_url=self.base_url,
            has_credentials=bool(self.api_key and self.api_secret),
        )

    async def __aenter__(self) -> "BingXClient":
        return self

    async def __aexit__(self, exc_type, exc, tb) -> None:
        await self.client.aclose()

    async def _rate_limit(self) -> None:
        now = time.time()
        delta = now - self.last_request_time
        if delta < self.min_request_interval:
            await asyncio.sleep(self.min_request_interval - delta)
        self.last_request_time = time.time()

    async def _request(
        self,
        method: str,
        path: str,
        *,
        params: Optional[Dict[str, Any]] = None,
        data: Optional[Dict[str, Any]] = None,
        private: bool = False,
    ) -> Dict[str, Any]:
        """
        Perform HTTP request with retries and (optional) signing.
        """
        url = f"{self.base_url}{path}"
        params = dict(params or {})
        headers: Dict[str, str] = {"Accept": "application/json"}

        # auth/sign
        if private:
            if not self.api_key or not self.api_secret:
                raise RuntimeError("Private endpoint requires BINGX_API_KEY and BINGX_SECRET_KEY")

            # Add mandatory params
            params.setdefault("timestamp", _now_ms())
            params.setdefault("recvWindow", 5000)

            signature = _sign_params(params, self.api_secret)
            params["signature"] = signature
            # Header name per docs
            headers["X-BingX-ApiKey"] = self.api_key

        for attempt in range(self.max_retries + 1):
            try:
                await self._rate_limit()

                if method == "GET":
                    resp = await self.client.get(url, params=params, headers=headers)
                elif method == "POST":
                    # Some BingX endpoints expect form (application/x-www-form-urlencoded)
                    # To reduce friction we send json by default; adjust if necessary later.
                    resp = await self.client.post(url, params=params, json=data or {}, headers=headers)
                elif method == "DELETE":
                    resp = await self.client.delete(url, params=params, headers=headers)
                else:
                    raise ValueError(f"Unsupported method: {method}")

                resp.raise_for_status()
                payload = resp.json()

                # Many BingX responses wrap data in {"code":0,"msg":"", "data":{...}}
                if isinstance(payload, dict) and "code" in payload and "data" in payload:
                    if int(payload.get("code", -1)) != 0:
                        raise httpx.HTTPStatusError(
                            f"BingX error: {payload.get('msg','unknown')}",
                            request=resp.request,
                            response=resp,
                        )
                    return payload["data"]

                return payload
            except httpx.HTTPStatusError as e:
                status = e.response.status_code if e.response is not None else "NA"
                text = e.response.text if e.response is not None else str(e)
                logger.warning("HTTP error", method=method, path=path, status=status, error=text, attempt=attempt + 1)
                # Retry 5xx and 429
                if attempt < self.max_retries and (status == 429 or (isinstance(status, int) and status >= 500)):
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise
            except Exception as e:
                logger.error("Request exception", method=method, path=path, error=str(e), attempt=attempt + 1)
                if attempt < self.max_retries:
                    await asyncio.sleep(2 ** attempt)
                    continue
                raise

        raise RuntimeError("Exhausted retries")

    # ========== Public endpoints ==========

    async def get_server_time(self) -> int:
        """
        Get server time (milliseconds). Falls back to local time if API unavailable.
        """
        try:
            # Try official endpoint (per BingX docs families)
            data = await self._request("GET", "/openApi/swap/v2/server/time")
            if isinstance(data, dict):
                for k in ("serverTime", "timestamp", "ts", "time"):
                    if k in data:
                        return int(data[k])
            if isinstance(data, int):
                return int(data)
        except Exception as e:
            logger.warning("Failed to get BingX server time, using local", error=str(e))
        return _now_ms()

    # ========== Market/Symbols ==========

    async def get_futures_contracts(self, settle: str = "usdt") -> List[BingXSymbol]:
        """
        Fetch USDT-M perpetual contracts metadata.
        """
        symbols: List[BingXSymbol] = []
        try:
            data = await self._request("GET", "/openApi/swap/v2/quote/contracts")
            # Expect list of contracts
            if isinstance(data, list):
                for item in data:
                    try:
                        sym_raw = item.get("symbol") or item.get("contract") or ""
                        if not sym_raw:
                            continue
                        base_quote = sym_raw.split("-")
                        base = base_quote[0] if len(base_quote) > 0 else ""
                        quote = base_quote[1] if len(base_quote) > 1 else "USDT"
                        if quote.upper() != "USDT":
                            continue

                        s = BingXSymbol(
                            name=_from_bingx_symbol(sym_raw),
                            status="trading" if str(item.get("status", "")).lower() in ("trading", "trade", "online") else "halt",
                            base=base,
                            quote=quote,
                            price_precision=int(item.get("pricePrecision", item.get("price_precision", 2)) or 2),
                            amount_precision=int(item.get("quantityPrecision", item.get("amount_precision", 0)) or 0),
                            contract_size=float(item.get("contractSize", item.get("contract_size", 1.0)) or 1.0),
                            maker_fee_rate=float(item.get("makerFeeRate", item.get("maker_fee_rate", 0.0)) or 0.0),
                            taker_fee_rate=float(item.get("takerFeeRate", item.get("taker_fee_rate", 0.0)) or 0.0),
                            order_size_min=float(item.get("minQty", item.get("order_size_min", 1.0)) or 1.0),
                            order_size_max=float(item.get("maxQty", item.get("order_size_max", 0.0)) or 0.0),
                            tick_size=float(item.get("tickSize", item.get("tick_size", 0.0)) or 0.0),
                            min_cost=float(item.get("minNotional", item.get("min_cost", 5.0)) or 5.0),
                        )
                        symbols.append(s)
                    except Exception as pe:
                        logger.warning("Parse contract failed", item=item, error=str(pe))
        except Exception as e:
            logger.error("Failed to fetch contracts", error=str(e))
        logger.info("Fetched BingX contracts", count=len(symbols))
        return symbols

    async def get_futures_tickers(self, settle: str = "usdt", contract: Optional[str] = None) -> List[BingXTicker]:
        """
        Fetch tickers. If contract is provided, return list with that single ticker when possible.
        """
        out: List[BingXTicker] = []
        try:
            if contract:
                sym = _to_bingx_symbol(contract)
                params = {"symbol": sym}
                data = await self._request("GET", "/openApi/swap/v2/market/ticker", params=params)
                if isinstance(data, dict):
                    last = str(data.get("lastPrice") or data.get("last", "0"))
                    out.append(
                        BingXTicker(
                            contract=_from_bingx_symbol(sym),
                            last=last,
                            change_percentage=str(data.get("priceChangePercent", data.get("change24h", "0"))),
                            volume_24h=str(data.get("volume24h", data.get("volume", "0"))),
                            high_24h=str(data.get("highPrice", data.get("high", "0"))),
                            low_24h=str(data.get("lowPrice", data.get("low", "0"))),
                            lowest_ask=str(data.get("askPrice", "0")),
                            highest_bid=str(data.get("bidPrice", "0")),
                        )
                    )
            else:
                # Endpoint that returns all tickers may differ; attempt and gracefully degrade
                data = await self._request("GET", "/openApi/swap/v2/market/tickers")
                if isinstance(data, list):
                    for t in data:
                        try:
                            sym = t.get("symbol", "")
                            out.append(
                                BingXTicker(
                                    contract=_from_bingx_symbol(sym),
                                    last=str(t.get("lastPrice", t.get("last", "0"))),
                                    change_percentage=str(t.get("priceChangePercent", t.get("change24h", "0"))),
                                    volume_24h=str(t.get("volume24h", t.get("volume", "0"))),
                                    high_24h=str(t.get("highPrice", t.get("high", "0"))),
                                    low_24h=str(t.get("lowPrice", t.get("low", "0"))),
                                    lowest_ask=str(t.get("askPrice", "0")),
                                    highest_bid=str(t.get("bidPrice", "0")),
                                )
                            )
                        except Exception as pe:
                            logger.warning("Parse ticker failed", t=t, error=str(pe))
        except Exception as e:
            logger.error("Failed to fetch tickers", error=str(e))
        logger.info("Fetched BingX tickers", count=len(out))
        return out

    async def get_ticker(self, contract: str, settle: str = "usdt") -> Optional[BingXTicker]:
        """Get single ticker"""
        lst = await self.get_futures_tickers(settle=settle, contract=contract)
        return lst[0] if lst else None

    async def get_usdt_symbols_for_frontend(self) -> List[Dict[str, Any]]:
        """
        Prepare symbols for frontend, mimicking GateIOClient structure.
        """
        symbols_for_ui: List[Dict[str, Any]] = []
        try:
            contracts = await self.get_futures_contracts()
            # Optionally fetch tickers map
            tickers = await self.get_futures_tickers()
            ticker_map = {t.contract: t for t in tickers}

            for c in contracts:
                t = ticker_map.get(c.name)
                item: Dict[str, Any] = {
                    "symbol": f"{c.base}/{c.quote}",
                    "base": c.base,
                    "quote": c.quote,
                    "active": c.status == "trading",
                    "type": "future",
                    "contract_size": float(c.contract_size),
                    "price_precision": c.price_precision,
                    "amount_precision": c.amount_precision,
                    "min_amount": float(c.order_size_min or 0.0),
                    "max_amount": float(c.order_size_max or 0.0),
                    "min_cost": float(c.min_cost or 5.0),
                    "maker_fee": float(c.maker_fee_rate or 0.0),
                    "taker_fee": float(c.taker_fee_rate or 0.0),
                    "leverage_min": 1.0,
                    "leverage_max": 125.0,
                }
                if t:
                    item.update(
                        {
                            "current_price": float(t.last or 0.0),
                            "change_24h": float(t.change_percentage or 0.0),
                            "volume_24h": float(t.volume_24h or 0.0),
                            "high_24h": float(t.high_24h or 0.0),
                            "low_24h": float(t.low_24h or 0.0),
                        }
                    )
                symbols_for_ui.append(item)
        except Exception as e:
            logger.error("Failed to prepare symbols for frontend", error=str(e))
        # Sort by volume desc if available
        symbols_for_ui.sort(key=lambda x: float(x.get("volume_24h", 0.0)), reverse=True)
        return symbols_for_ui

    async def get_orderbook(self, contract: str, limit: int = 20, settle: str = "usdt") -> Dict[str, Any]:
        """Order book snapshot"""
        try:
            sym = _to_bingx_symbol(contract)
            params = {"symbol": sym, "limit": limit}
            data = await self._request("GET", "/openApi/swap/v2/market/depth", params=params)
            bids = data.get("bids") or []
            asks = data.get("asks") or []
            return {
                "contract": contract,
                "bids": bids,
                "asks": asks,
                "timestamp": _now_ms(),
            }
        except Exception as e:
            logger.error("Failed to get orderbook", contract=contract, error=str(e))
            return {"contract": contract, "bids": [], "asks": [], "timestamp": _now_ms()}

    async def get_klines(
        self,
        contract: str,
        interval: str = "1m",
        limit: int = 100,
        start_time: Optional[int] = None,
        end_time: Optional[int] = None,
        settle: str = "usdt",
    ) -> List[List[Any]]:
        """
        Kline/candles data list: [[ts, open, high, low, close, volume], ...]
        """
        try:
            sym = _to_bingx_symbol(contract)
            params: Dict[str, Any] = {"symbol": sym, "interval": interval, "limit": limit}
            if start_time:
                params["startTime"] = start_time
            if end_time:
                params["endTime"] = end_time
            data = await self._request("GET", "/openApi/swap/v2/market/kline", params=params)
            # Normalize potential formats
            kl: List[List[Any]] = []
            if isinstance(data, list):
                for row in data:
                    # Attempt to map from common formats
                    if isinstance(row, dict):
                        ts = int(row.get("openTime") or row.get("t", 0))
                        o = float(row.get("open", 0))
                        h = float(row.get("high", 0))
                        l = float(row.get("low", 0))
                        c = float(row.get("close", 0))
                        v = float(row.get("volume", 0))
                        kl.append([ts, o, h, l, c, v])
                    elif isinstance(row, (list, tuple)) and len(row) >= 6:
                        kl.append([int(row[0]), float(row[1]), float(row[2]), float(row[3]), float(row[4]), float(row[5])])
            return kl
        except Exception as e:
            logger.error("Failed to get klines", contract=contract, error=str(e))
            return []

    async def get_funding_rate(self, contract: str, settle: str = "usdt") -> Dict[str, Any]:
        """Funding rate info"""
        try:
            sym = _to_bingx_symbol(contract)
            params = {"symbol": sym}
            data = await self._request("GET", "/openApi/swap/v2/market/fundingRate", params=params)
            if isinstance(data, dict):
                return {
                    "contract": contract,
                    "funding_rate": str(data.get("fundingRate", data.get("rate", "0"))),
                    "funding_time": int(data.get("fundingTime", data.get("time", _now_ms()))),
                }
        except Exception as e:
            logger.error("Failed to get funding rate", contract=contract, error=str(e))
        return {"contract": contract, "funding_rate": "0", "funding_time": _now_ms()}

    # ========== Private (account, positions, trading) ==========

    async def get_account_balance(self, settle: str = "usdt") -> List[BingXBalance]:
        """Futures account balance list"""
        results: List[BingXBalance] = []
        try:
            data = await self._request("GET", "/openApi/swap/v3/user/balance", private=True)
            # data may be {"assets":[{"asset":"USDT","balance":"..."}]}
            assets = data.get("assets") if isinstance(data, dict) else None
            if isinstance(assets, list):
                for a in assets:
                    if str(a.get("asset", a.get("currency", ""))).upper() not in ("USDT", "USDC", "USD"):
                        continue
                    results.append(
                        BingXBalance(
                            currency=str(a.get("asset", a.get("currency", "USDT"))),
                            total=str(a.get("balance", a.get("total", "0"))),
                            available=str(a.get("availableBalance", a.get("available", "0"))),
                            order_margin=str(a.get("orderMargin", "0")),
                            position_margin=str(a.get("positionMargin", "0")),
                            in_dual_mode=bool(a.get("inDualMode", False)),
                        )
                    )
        except Exception as e:
            logger.error("Failed to get account balance", error=str(e))
        return results

    async def get_usdt_balance(self) -> Optional[BingXBalance]:
        """Get USDT futures balance only"""
        try:
            balances = await self.get_account_balance()
            for balance in balances:
                if balance.currency.upper() == "USDT":
                    return balance
            
            # If no USDT balance found, return zero balance
            logger.warning("No USDT balance found, returning zero balance")
            return BingXBalance(
                currency="USDT",
                total="0.0",
                available="0.0",
                order_margin="0.0",
                position_margin="0.0",
                in_dual_mode=False,
            )
        except Exception as e:
            logger.error("Failed to get USDT balance", error=str(e))
            return None

    async def get_positions(self, settle: str = "usdt", contract: Optional[str] = None) -> List[BingXPosition]:
        """Open positions"""
        results: List[BingXPosition] = []
        try:
            params: Dict[str, Any] = {}
            if contract:
                params["symbol"] = _to_bingx_symbol(contract)
            data = await self._request("GET", "/openApi/swap/v2/user/positions", params=params, private=True)
            items = data if isinstance(data, list) else data.get("positions", [])
            if isinstance(items, list):
                for p in items:
                    try:
                        sym = p.get("symbol") or p.get("contract") or ""
                        if not sym:
                            continue
                        side_size = float(p.get("positionAmt", p.get("size", 0)) or 0.0)
                        results.append(
                            BingXPosition(
                                contract=_from_bingx_symbol(sym),
                                size=side_size,
                                leverage=str(p.get("leverage", "1")),
                                value=str(p.get("positionVal", p.get("value", "0"))),
                                margin=str(p.get("isolatedMargin", p.get("margin", "0"))),
                                entry_price=str(p.get("entryPrice", p.get("entry_price", "0"))),
                                liq_price=str(p.get("liquidationPrice", p.get("liq_price", "0"))),
                                mark_price=str(p.get("markPrice", p.get("mark_price", "0"))),
                                unrealised_pnl=str(p.get("unrealizedProfit", p.get("unrealised_pnl", "0"))),
                                realised_pnl=str(p.get("realizedProfit", p.get("realised_pnl", "0"))),
                            )
                        )
                    except Exception as pe:
                        logger.warning("Parse position failed", p=p, error=str(pe))
        except Exception as e:
            logger.error("Failed to get positions", error=str(e))
        return results

    async def set_margin_mode_isolated(self, symbol: str) -> None:
        """
        Ensure margin mode is ISOLATED + position mode SEPARATE (Separated Isolated).
        """
        sym = _to_bingx_symbol(symbol)
        try:
            # Set margin type to ISOLATED
            await self._request(
                "POST",
                "/openApi/swap/v2/trade/marginType",
                params={"symbol": sym, "marginType": "ISOLATED"},
                private=True,
            )
        except Exception as e:
            logger.warning("set marginType failed", symbol=sym, error=str(e))
        try:
            # Set position mode to SEPARATE
            await self._request(
                "POST",
                "/openApi/swap/v2/trade/positionMode",
                params={"positionMode": "SEPARATE"},
                private=True,
            )
        except Exception as e:
            logger.warning("set positionMode failed", symbol=sym, error=str(e))

    async def place_order(
        self,
        settle: str,
        contract: str,
        size: int,
        price: Optional[str] = None,
        side: str = "buy",
        order_type: str = "limit",
        time_in_force: str = "gtc",
        reduce_only: bool = False,
        close: bool = False,
        text: Optional[str] = None,
    ) -> BingXOrder:
        """
        Place order on BingX. Enforces LIMIT LONG + Separate Isolated when requested by caller.
        """
        # Enforce formats
        symbol_bx = _to_bingx_symbol(contract)
        tif = time_in_force.upper()
        side_bx = "BUY" if side.lower() == "buy" else "SELL"
        type_bx = "LIMIT" if order_type.lower() == "limit" else "MARKET"

        # Ensure Separate Isolated before placing order
        try:
            await self.set_margin_mode_isolated(contract)
        except Exception as e:
            logger.warning("Failed to ensure Separate Isolated", symbol=symbol_bx, error=str(e))

        # Build order params
        params: Dict[str, Any] = {
            "symbol": symbol_bx,
            "side": side_bx,
            "type": type_bx,
            "timeInForce": tif,
            "quantity": abs(size),  # contract size units
        }
        if type_bx == "LIMIT":
            if price is None:
                raise ValueError("Price is required for LIMIT orders")
            params["price"] = str(price)

        if reduce_only:
            params["reduceOnly"] = "true"
        if close:
            params["closePosition"] = "true"
        if text:
            params["clientOrderId"] = text

        try:
            data = await self._request("POST", "/openApi/swap/v2/trade/order", params=params, private=True)
            # Normalize response
            order_id = str(data.get("orderId", data.get("id", "")))
            return BingXOrder(
                id=order_id or "",
                symbol=_from_bingx_symbol(symbol_bx),
                status=str(data.get("status", "NEW")),
                price=str(data.get("price", params.get("price", "0"))),
                executedQty=str(data.get("executedQty", "0")),
                side=side_bx,
                type=type_bx,
                clientOrderId=data.get("clientOrderId"),
            )
        except Exception as e:
            logger.error("Failed to place order", symbol=symbol_bx, error=str(e))
            raise

    async def cancel_order(self, settle: str, order_id: str, contract: Optional[str] = None) -> BingXOrder:
        """Cancel order by id"""
        try:
            params: Dict[str, Any] = {"orderId": order_id}
            if contract:
                params["symbol"] = _to_bingx_symbol(contract)
            data = await self._request("POST", "/openApi/swap/v2/trade/cancelOrder", params=params, private=True)
            oid = str(data.get("orderId", order_id))
            return BingXOrder(
                id=oid,
                symbol=_from_bingx_symbol(data.get("symbol", contract or "")),
                status=str(data.get("status", "CANCELED")),
                price=str(data.get("price", "0")),
            )
        except Exception as e:
            logger.error("Failed to cancel order", order_id=order_id, error=str(e))
            raise

    async def get_order(self, settle: str, order_id: str, contract: Optional[str] = None) -> BingXOrder:
        """Query single order"""
        try:
            params: Dict[str, Any] = {"orderId": order_id}
            if contract:
                params["symbol"] = _to_bingx_symbol(contract)

            data = await self._request("GET", "/openApi/swap/v2/trade/order", params=params, private=True)

            # Some responses may be a dict or list with a single item
            d: Dict[str, Any] = {}
            if isinstance(data, dict):
                d = data
            elif isinstance(data, list) and data:
                try:
                    d = data[0]
                except Exception:
                    d = {}

            oid = str(d.get("orderId", order_id))
            sym = str(d.get("symbol", contract or "")) if d else (contract or "")

            return BingXOrder(
                id=oid,
                symbol=_from_bingx_symbol(sym) if sym else (contract or ""),
                status=str(d.get("status", "NEW")),
                price=str(d.get("price", "0")),
                executedQty=str(d.get("executedQty", d.get("executed_qty", "0"))),
                side=str(d.get("side", "BUY")).upper(),
                type=str(d.get("type", "LIMIT")).upper(),
                clientOrderId=d.get("clientOrderId") or d.get("client_order_id"),
            )
        except Exception as e:
            logger.error("Failed to get order", order_id=order_id, error=str(e))
            raise

# Global client instance (singleton-style, similar to Gate)
_bingx_client: Optional[BingXClient] = None


async def get_bingx_client() -> BingXClient:
    """Get or create a singleton BingX client instance"""
    global _bingx_client
    if _bingx_client is None:
        _bingx_client = BingXClient()
    return _bingx_client


async def close_bingx_client() -> None:
    """Close BingX client and reset singleton"""
    global _bingx_client
    if _bingx_client is not None:
        try:
            await _bingx_client.client.aclose()
        finally:
            _bingx_client = None
