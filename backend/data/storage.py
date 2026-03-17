from dataclasses import dataclass
from typing import Iterable, List, Protocol

from backend.core.models import OrderBookLevel, OrderBookSnapshot, Side, TradePrint


@dataclass
class Candle:
    symbol: str
    open_time: float
    close_time: float
    open: float
    high: float
    low: float
    close: float
    volume: float


class HistoricalDataProvider(Protocol):
    """
    Generic interface for backtest data providers.
    You can later implement:
    - TimescaleDBHistoricalProvider
    - CSVHistoricalProvider
    - ParquetHistoricalProvider
    """

    def iter_orderbooks(self, symbol: str) -> Iterable[OrderBookSnapshot]:
        ...

    def iter_trades(self, symbol: str) -> Iterable[TradePrint]:
        ...


class DummyHistoricalProvider:
    """
    Minimal example provider so that backtest code can run
    without a real database. Replace with a concrete provider
    once you have historical data stored.
    """

    def __init__(self, symbol: str) -> None:
        self.symbol = symbol

    def iter_orderbooks(self, symbol: str) -> Iterable[OrderBookSnapshot]:
        if symbol != self.symbol:
            return []
        # No real data yet: return empty list.
        return []

    def iter_trades(self, symbol: str) -> Iterable[TradePrint]:
        if symbol != self.symbol:
            return []
        # No real data yet: return empty list.
        return []

