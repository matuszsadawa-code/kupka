"""
Exchange API endpoints
"""
import time
from typing import Any, Dict, List, Optional

import structlog
from fastapi import APIRouter, HTTPException, Query
from pydantic import BaseModel

from ....infrastructure.external.bingx.client import get_bingx_client as get_gate_client

logger = structlog.get_logger(__name__)

router = APIRouter(prefix="/exchange", tags=["exchange"])


class SymbolInfo(BaseModel):
    """Symbol information response"""

    symbol: str
    base_asset: str
    quote_asset: str
    status: str
    price_precision: int
    quantity_precision: int
    min_quantity: float
    max_quantity: float
    tick_size: float
    lot_size: float
    contract_size: float
    mark_price: Optional[float] = None
    index_price: Optional[float] = None


class BalanceInfo(BaseModel):
    """Balance information response"""

    asset: str
    available: float
    locked: float
    total: float


class PositionInfo(BaseModel):
    """Position information response"""

    symbol: str
    side: str
    size: float
    notional: float
    entry_price: float
    mark_price: float
    unrealized_pnl: float
    percentage: float
    leverage: int
    margin: float


class OrderBookLevel(BaseModel):
    """Order book level"""

    price: float
    quantity: float


class OrderBookResponse(BaseModel):
    """Order book response"""

    symbol: str
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]
    timestamp: int


class TickerResponse(BaseModel):
    """Ticker response"""

    symbol: str
    last_price: float
    bid_price: float
    ask_price: float
    high_24h: float
    low_24h: float
    volume_24h: float
    change_24h: float
    change_24h_pct: float
    timestamp: int


@router.get("/ping")
async def ping_exchange() -> Dict[str, Any]:
    """Ping exchange to check connectivity"""
    try:
        client = await get_gate_client()

        # Test connection with a simple API call
        server_time = await client.get_server_time()

        return {
            "status": "ok",
            "exchange": "bingx",
            "server_time": server_time,
            "message": "Connection successful",
        }

    except Exception as e:
        logger.error("Exchange ping failed", error=str(e))
        raise HTTPException(
            status_code=503, detail=f"Exchange connection failed: {str(e)}"
        )


@router.get("/symbols")
async def get_symbols(
    quote_asset: str = Query("USDT", description="Quote asset filter"),
    status: Optional[str] = Query(
        None, description="Filter by status (active/inactive)"
    ),
) -> List[Dict[str, Any]]:
    """
    Get trading symbols with current prices

    Returns list of available futures symbols with their specifications
    and current prices.
    """
    try:
        client = await get_gate_client()

        # Get symbols with current prices for frontend
        symbols_data = await client.get_usdt_symbols_for_frontend()
        logger.info(
            "Retrieved symbols with prices from BingX", count=len(symbols_data)
        )

        # Filter by status if provided
        if status:
            status_filter = status.lower() == "trading"
            symbols_data = [
                s for s in symbols_data if s.get("active", False) == status_filter
            ]

        # Convert to expected format
        symbols = []
        for symbol_data in symbols_data:
            symbol_info = {
                "symbol": symbol_data["symbol"].replace(
                    "/", "_"
                ),  # Convert back to Gate.io format
                "base_asset": symbol_data["base"],
                "quote_asset": symbol_data["quote"],
                "status": "trading" if symbol_data.get("active", False) else "halt",
                "price_precision": symbol_data.get("price_precision", 2),
                "quantity_precision": symbol_data.get("amount_precision", 0),
                "min_quantity": symbol_data.get("min_amount", 1.0),
                "max_quantity": symbol_data.get("max_amount", 1000000.0),
                "tick_size": 10 ** (-symbol_data.get("price_precision", 2)),
                "lot_size": symbol_data.get("min_amount", 1.0),
                "contract_size": symbol_data.get("contract_size", 1.0),
                "mark_price": symbol_data.get("current_price"),
                "index_price": symbol_data.get("current_price"),
                "current_price": symbol_data.get("current_price"),  # Add current price
                "change_24h": symbol_data.get("change_24h", 0.0),
                "volume_24h": symbol_data.get("volume_24h", 0.0),
                "high_24h": symbol_data.get("high_24h", 0.0),
                "low_24h": symbol_data.get("low_24h", 0.0),
            }
            symbols.append(symbol_info)

        logger.info(
            "Retrieved symbols with prices", count=len(symbols), quote_asset=quote_asset
        )
        return symbols

    except Exception as e:
        logger.error("Failed to get symbols", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve symbols: {str(e)}"
        )


@router.get("/balance", response_model=List[BalanceInfo])
async def get_balance() -> List[BalanceInfo]:
    """Get account balance"""
    try:
        client = await get_gate_client()

        # Check if API keys are configured
        if not client.api_key or not client.api_secret:
            # Return mock data for testing when API keys are not configured
            logger.warning("API keys not configured, returning mock balance data")
            return [
                BalanceInfo(asset="USDT", available=1000.0, locked=0.0, total=1000.0)
            ]

        # Get futures account balance
        balance_data = await client.get_account_balance()

        balances = []
        for asset_data in balance_data:
            balance = BalanceInfo(
                asset=asset_data.currency,
                available=float(asset_data.available),
                locked=float(
                    asset_data.order_margin
                ),  # Use order_margin as locked funds
                total=float(asset_data.total),
            )
            balances.append(balance)

        logger.info("Retrieved balance", assets=len(balances))
        return balances

    except Exception as e:
        logger.error("Failed to get balance", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve balance: {str(e)}"
        )


@router.get("/positions", response_model=List[PositionInfo])
async def get_positions(
    symbol: Optional[str] = Query(None, description="Filter by symbol")
) -> List[PositionInfo]:
    """Get open positions"""
    try:
        client = await get_gate_client()

        # Get futures positions
        positions_data = await client.get_positions()

        positions = []
        for pos_data in positions_data:
            if symbol and pos_data.contract != symbol:
                continue

            if float(pos_data.size) == 0:  # Skip empty positions
                continue

            position = PositionInfo(
                symbol=pos_data.contract,
                side="long" if float(pos_data.size) > 0 else "short",
                size=abs(float(pos_data.size)),
                notional=float(pos_data.value),
                entry_price=float(pos_data.entry_price),
                mark_price=float(pos_data.mark_price),
                unrealized_pnl=float(pos_data.unrealised_pnl),
                percentage=0.0,  # ROE nie jest dostępne w GateIOPosition
                leverage=int(pos_data.leverage),
                margin=float(pos_data.margin),
            )
            positions.append(position)

        logger.info("Retrieved positions", count=len(positions))
        return positions

    except Exception as e:
        logger.error("Failed to get positions", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve positions: {str(e)}"
        )


@router.get("/orderbook/{symbol}", response_model=OrderBookResponse)
async def get_orderbook(
    symbol: str,
    limit: int = Query(20, ge=1, le=100, description="Number of levels per side"),
) -> OrderBookResponse:
    """Get order book for symbol"""
    try:
        client = await get_gate_client()

        # Get order book
        orderbook_data = await client.get_orderbook(symbol, limit)

        bids = [
            OrderBookLevel(price=float(level[0]), quantity=float(level[1]))
            for level in orderbook_data["bids"]
        ]

        asks = [
            OrderBookLevel(price=float(level[0]), quantity=float(level[1]))
            for level in orderbook_data["asks"]
        ]

        orderbook = OrderBookResponse(
            symbol=symbol,
            bids=bids,
            asks=asks,
            timestamp=orderbook_data.get("timestamp", 0),
        )

        return orderbook

    except Exception as e:
        logger.error("Failed to get orderbook", symbol=symbol, error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve orderbook: {str(e)}"
        )


@router.get("/ticker/{symbol}", response_model=TickerResponse)
async def get_ticker(symbol: str) -> TickerResponse:
    """Get ticker information for symbol"""
    try:
        client = await get_gate_client()

        # Get ticker
        ticker_data = await client.get_ticker(symbol)
        
        if ticker_data is None:
            raise HTTPException(status_code=404, detail=f"Ticker not found for symbol {symbol}")

        ticker = TickerResponse(
            symbol=symbol,
            last_price=float(ticker_data.last),
            bid_price=float(ticker_data.highest_bid),
            ask_price=float(ticker_data.lowest_ask),
            high_24h=float(ticker_data.high_24h),
            low_24h=float(ticker_data.low_24h),
            volume_24h=float(ticker_data.volume_24h),
            change_24h=0.0,  # Calculate from last and previous
            change_24h_pct=float(ticker_data.change_percentage),
            timestamp=int(time.time() * 1000),
        )

        return ticker

    except Exception as e:
        logger.error("Failed to get ticker", symbol=symbol, error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve ticker: {str(e)}"
        )


@router.get("/klines/{symbol}")
async def get_klines(
    symbol: str,
    interval: str = Query("1m", description="Kline interval (1m, 5m, 15m, 1h, 4h, 1d)"),
    limit: int = Query(100, ge=1, le=1000, description="Number of klines"),
    start_time: Optional[int] = Query(None, description="Start timestamp"),
    end_time: Optional[int] = Query(None, description="End timestamp"),
) -> Dict[str, Any]:
    """Get kline/candlestick data"""
    try:
        client = await get_gate_client()

        # Get klines
        klines_data = await client.get_klines(
            contract=symbol,
            interval=interval,
            limit=limit,
            start_time=start_time,
            end_time=end_time,
        )

        # Format klines data
        klines = []
        for kline in klines_data:
            kline_data = {
                "timestamp": int(kline[0]),
                "open": float(kline[1]),
                "high": float(kline[2]),
                "low": float(kline[3]),
                "close": float(kline[4]),
                "volume": float(kline[5]),
            }
            klines.append(kline_data)

        return {"symbol": symbol, "interval": interval, "klines": klines}

    except Exception as e:
        logger.error("Failed to get klines", symbol=symbol, error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve klines: {str(e)}"
        )


@router.get("/funding-rate/{symbol}")
async def get_funding_rate(symbol: str) -> Dict[str, Any]:
    """Get funding rate for symbol"""
    try:
        client = await get_gate_client()

        # Get funding rate
        funding_data = await client.get_funding_rate(symbol)

        return {
            "symbol": symbol,
            "funding_rate": float(funding_data.get("funding_rate", 0)),
            "funding_time": int(funding_data.get("funding_time", 0)),
            "next_funding_time": int(funding_data.get("next_funding_time", 0)),
        }

    except Exception as e:
        logger.error("Failed to get funding rate", symbol=symbol, error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve funding rate: {str(e)}"
        )


@router.get("/trading-fees")
async def get_trading_fees() -> Dict[str, Any]:
    """Get trading fees information"""
    try:
        client = await get_gate_client()

        # Get sample contract to extract fee information
        contracts = await client.get_futures_contracts()
        if not contracts:
            raise HTTPException(status_code=404, detail="No contracts found")
        
        # Use first contract as sample for fee rates
        sample_contract = contracts[0]

        return {
            "maker_fee": float(sample_contract.maker_fee_rate),
            "taker_fee": float(sample_contract.taker_fee_rate),
            "futures_maker_fee": float(sample_contract.maker_fee_rate),
            "futures_taker_fee": float(sample_contract.taker_fee_rate),
        }

    except Exception as e:
        logger.error("Failed to get trading fees", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve trading fees: {str(e)}"
        )


@router.get("/server-time")
async def get_server_time() -> Dict[str, Any]:
    """Get server time and local time difference"""
    try:
        client = await get_gate_client()
        server_time = await client.get_server_time()

        return {
            "server_time": server_time,
            "local_time": int(time.time() * 1000),
            "time_diff": server_time - int(time.time() * 1000),
        }

    except Exception as e:
        logger.error("Failed to get server time", error=str(e))
        raise HTTPException(
            status_code=500, detail=f"Failed to retrieve server time: {str(e)}"
        )
