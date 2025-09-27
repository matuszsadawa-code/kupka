"""
BingX USDT-M Perpetual Futures WebSocket Client (async)

Notes:
- BingX has multiple WS gateways across product lines. Defaults here are based on
  public references and can be overridden via environment variables.
- This client provides a minimal, resilient scaffold with:
  - connect/close lifecycle
  - run loop with auto-reconnect and exponential backoff
  - heartbeat/ping task
  - basic subscribe helpers (tickers, orderbook, klines)
- Topics/message schemas can vary. Adjust subscribe payloads according to the
  latest BingX documentation for your specific product line.

Environment variables:
- BINGX_TESTNET=true|false           (default: true)
- BINGX_WS_URL                       (prod WS URL)
- BINGX_TESTNET_WS_URL               (testnet WS URL)

Example usage:

    import asyncio
    from app.infrastructure.external.bingx.websocket import BingXWebSocketClient

    async def main():
        client = BingXWebSocketClient()
        async def on_message(msg: dict | list | str):
            print("WS:", msg)

        await client.connect()
        await client.subscribe_tickers(["BTC_USDT"])
        await client.run(on_message)

    if __name__ == "__main__":
        asyncio.run(main())

"""
from __future__ import annotations

import asyncio
import json
import os
import signal
import structlog
from contextlib import suppress
from typing import Any, Awaitable, Callable, Iterable, Optional

import websockets
from websockets import WebSocketClientProtocol

logger = structlog.get_logger(__name__)


def _to_bingx_symbol(symbol: str) -> str:
    """Convert internal symbol format BTC_USDT -> BTC-USDT"""
    return symbol.replace("_", "-").upper()


def _from_bingx_symbol(symbol: str) -> str:
    """Convert BingX symbol format BTC-USDT -> BTC_USDT"""
    return symbol.replace("-", "_").upper()


class BingXWebSocketClient:
    """
    Resilient BingX WebSocket client for market data streams.
    """

    def __init__(
        self,
        ws_url: Optional[str] = None,
        use_testnet: Optional[bool] = None,
        ping_interval: int = 20,
        reconnect_base_delay: float = 1.0,
        reconnect_max_delay: float = 30.0,
    ) -> None:
        # Config
        self.use_testnet = (
            use_testnet
            if use_testnet is not None
            else os.getenv("BINGX_TESTNET", "true").lower() == "true"
        )
        default_prod = "wss://open-api-swap.bingx.com/market"
        default_testnet = "wss://open-api-swap-vst.bingx.com/market"

        if ws_url:
            self.ws_url = ws_url
        else:
            self.ws_url = (
                os.getenv("BINGX_TESTNET_WS_URL", default_testnet)
                if self.use_testnet
                else os.getenv("BINGX_WS_URL", default_prod)
            )

        self._ws: Optional[WebSocketClientProtocol] = None
        self._ping_task: Optional[asyncio.Task] = None
        self._reader_task: Optional[asyncio.Task] = None
        self._stop = asyncio.Event()

        self.ping_interval = ping_interval
        self.reconnect_base_delay = reconnect_base_delay
        self.reconnect_max_delay = reconnect_max_delay

        # Simple subscription cache (raw frames) to re-send after reconnect
        self._subscriptions: list[dict[str, Any]] = []

        logger.info(
            "Initialized BingX WebSocket client",
            ws_url=self.ws_url,
            testnet=self.use_testnet,
        )

    async def connect(self) -> None:
        """Open the WebSocket connection and start heartbeat."""
        await self._ensure_closed()
        logger.info("Connecting to BingX WS", url=self.ws_url)
        self._ws = await websockets.connect(self.ws_url, ping_interval=None, ping_timeout=None)
        logger.info("BingX WS connected")
        # Start heartbeat
        self._ping_task = asyncio.create_task(self._heartbeat())
        # Re-subscribe previous topics if any
        await self._resubscribe_all()

    async def close(self) -> None:
        """Close the WebSocket connection and cancel tasks."""
        self._stop.set()
        if self._ping_task:
            self._ping_task.cancel()
            with suppress(Exception):
                await self._ping_task
            self._ping_task = None
        await self._ensure_closed()
        logger.info("BingX WS closed")

    async def _ensure_closed(self) -> None:
        if self._ws and not self._ws.closed:
            with suppress(Exception):
                await self._ws.close()
        self._ws = None

    async def _heartbeat(self) -> None:
        """Send periodic ping frames (as text 'ping') to keep connection alive."""
        try:
            while not self._stop.is_set():
                await asyncio.sleep(self.ping_interval)
                if self._ws is None:
                    continue
                try:
                    await self._ws.send("ping")
                    logger.debug("WS ping sent")
                except Exception as e:
                    logger.warning("WS ping failed", error=str(e))
        except asyncio.CancelledError:
            pass

    async def run(self, on_message: Callable[[Any], Awaitable[None]]) -> None:
        """
        Start the read loop. Auto-reconnects on failures with exponential backoff.
        """
        backoff = self.reconnect_base_delay
        while not self._stop.is_set():
            try:
                if self._ws is None or self._ws.closed:
                    await self.connect()

                assert self._ws is not None
                async for raw in self._ws:
                    try:
                        msg: Any
                        if isinstance(raw, (bytes, bytearray)):
                            # Try decode as utf-8 then JSON
                            text = raw.decode("utf-8", errors="ignore")
                            with suppress(Exception):
                                msg = json.loads(text)
                                await on_message(msg)
                                continue
                            # Fallback: pass raw text
                            msg = text
                        else:
                            text = str(raw)
                            try:
                                msg = json.loads(text)
                            except Exception:
                                msg = text
                        await on_message(msg)
                    except Exception as pe:
                        logger.warning("WS on_message handler failed", error=str(pe))
                # If we exit the 'async for', connection closed
                raise ConnectionError("WS stream ended")
            except Exception as e:
                logger.warning("WS disconnected, will reconnect", error=str(e), backoff=backoff)
                await self._ensure_closed()
                await asyncio.sleep(backoff)
                backoff = min(backoff * 2, self.reconnect_max_delay)
                continue

    # ------------- Subscriptions -------------

    async def subscribe_raw(self, payload: dict[str, Any]) -> None:
        """
        Send a raw subscription payload and store it for automatic re-subscribe.
        """
        self._subscriptions.append(payload)
        await self._send_json(payload)

    async def _resubscribe_all(self) -> None:
        if not self._subscriptions:
            return
        logger.info("Re-subscribing topics", count=len(self._subscriptions))
        # Re-send in sequence
        for p in self._subscriptions:
            try:
                await self._send_json(p)
            except Exception as e:
                logger.warning("Failed to resubscribe payload", payload=p, error=str(e))

    async def _send_json(self, payload: dict[str, Any]) -> None:
        if self._ws is None or self._ws.closed:
            raise ConnectionError("WS not connected")
        text = json.dumps(payload)
        await self._ws.send(text)
        logger.debug("WS send", payload=payload)

    # ------------- Helpers (adjust to actual BingX topics) -------------

    async def subscribe_tickers(self, symbols: Iterable[str]) -> None:
        """
        Subscribe to tickers. Adjust the 'topic'/'event' fields according to BingX docs.
        This uses a generic topic naming convention.
        """
        params = [{"symbol": _to_bingx_symbol(s)} for s in symbols]
        payload = {
            "id": int(asyncio.get_event_loop().time() * 1000),
            "method": "subscribe",
            "topic": "ticker",
            "params": params,
        }
        await self.subscribe_raw(payload)

    async def subscribe_orderbook(self, symbols: Iterable[str], depth: int = 20) -> None:
        """
        Subscribe to orderbook snapshots/updates. Adjust according to docs.
        """
        params = [{"symbol": _to_bingx_symbol(s), "level": depth} for s in symbols]
        payload = {
            "id": int(asyncio.get_event_loop().time() * 1000),
            "method": "subscribe",
            "topic": "depth",
            "params": params,
        }
        await self.subscribe_raw(payload)

    async def subscribe_klines(self, symbol: str, interval: str = "1m") -> None:
        """
        Subscribe to kline/candlestick stream. Adjust according to docs.
        """
        payload = {
            "id": int(asyncio.get_event_loop().time() * 1000),
            "method": "subscribe",
            "topic": "kline",
            "params": [{"symbol": _to_bingx_symbol(symbol), "interval": interval}],
        }
        await self.subscribe_raw(payload)


# ---- Graceful shutdown utility ----
def _setup_signal_handlers(stop_event: asyncio.Event) -> None:
    loop = asyncio.get_event_loop()
    for sig in (signal.SIGINT, signal.SIGTERM):
        with suppress(NotImplementedError):
            loop.add_signal_handler(sig, stop_event.set)
