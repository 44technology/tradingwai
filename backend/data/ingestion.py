import asyncio
import json
from typing import Awaitable, Callable, List, Optional

import aiohttp

from backend.core.models import OrderBookLevel, OrderBookSnapshot, Side, TradePrint


OrderBookCallback = Callable[[OrderBookSnapshot], Awaitable[None]]
TradeCallback = Callable[[TradePrint], Awaitable[None]]


class BinanceIngestionService:
    """
    Phase 1: minimal Binance futures WebSocket ingestion (orderbook + trades).
    This is intentionally simplified and should be hardened for production use.
    """

    def __init__(
        self,
        symbols: List[str],
        on_orderbook: OrderBookCallback,
        on_trade: TradeCallback,
        ws_url: Optional[str] = None,
    ) -> None:
        from backend.core.config import Settings

        self.settings = Settings()
        self.symbols = [s.lower() for s in symbols]
        self.on_orderbook = on_orderbook
        self.on_trade = on_trade
        self.ws_url = ws_url or self.settings.BINANCE_WS_URL

    async def run(self) -> None:
        stream_names = []
        for symbol in self.symbols:
            # depth@100ms + trade stream
            stream_names.append(f"{symbol}@depth20@100ms")
            stream_names.append(f"{symbol}@trade")

        params = "/".join(stream_names)
        url = f"{self.ws_url}?streams={params}"

        async with aiohttp.ClientSession() as session:
            async with session.ws_connect(url, heartbeat=30) as ws:
                async for msg in ws:
                    if msg.type == aiohttp.WSMsgType.TEXT:
                        await self._handle_message(msg.data)
                    elif msg.type == aiohttp.WSMsgType.ERROR:
                        break

    async def _handle_message(self, raw: str) -> None:
        data = json.loads(raw)
        stream = data.get("stream")
        payload = data.get("data", {})

        if not stream or not payload:
            return

        if stream.endswith("depth20@100ms"):
            await self._handle_depth(payload)
        elif stream.endswith("@trade"):
            await self._handle_trade(payload)

    async def _handle_depth(self, d: dict) -> None:
        symbol = d["s"].lower()
        ts = d["E"] / 1000.0

        bids = [
            OrderBookLevel(price=float(price), size=float(size)) for price, size in d["b"]
        ]
        asks = [
            OrderBookLevel(price=float(price), size=float(size)) for price, size in d["a"]
        ]

        snapshot = OrderBookSnapshot(
            symbol=symbol,
            bids=bids,
            asks=asks,
            ts=ts,
        )
        await self.on_orderbook(snapshot)

    async def _handle_trade(self, t: dict) -> None:
        symbol = t["s"].lower()
        ts = t["T"] / 1000.0

        side = Side.BUY if t.get("m") is False else Side.SELL

        trade = TradePrint(
            symbol=symbol,
            price=float(t["p"]),
            size=float(t["q"]),
            side=side,
            ts=ts,
        )
        await self.on_trade(trade)

