import asyncio
from typing import Dict, List

from backend.core.config import Settings
from backend.core.models import OrderBookSnapshot, TradePrint
from backend.data.storage import DummyHistoricalProvider, HistoricalDataProvider
from backend.execution.engine import ExecutionEngine
from backend.features.builder import FeatureBuilder
from backend.liquidity.scanner import LiquidityScanner
from backend.risk.engine import RiskEngine
from backend.strategy.phase1_strategy import Phase1Strategy


class BacktestRunner:
    """
    Reuses Phase1Strategy on historical data.
    Timeline:
    - Merge orderbook + trade streams in time order
    - Feed events into strategy as if they were live
    TODO:
    - Track positions, PnL, drawdown
    - Plug into real HistoricalDataProvider implementation
    """

    def __init__(self, provider: HistoricalDataProvider, settings: Settings) -> None:
        self.provider = provider
        self.settings = settings

        liquidity_scanner = LiquidityScanner()
        feature_builder = FeatureBuilder()
        risk_engine = RiskEngine(settings=settings)
        execution_engine = ExecutionEngine(settings=settings)

        self.strategy = Phase1Strategy(
            liquidity_scanner=liquidity_scanner,
            feature_builder=feature_builder,
            risk_engine=risk_engine,
            execution_engine=execution_engine,
            settings=settings,
        )

    async def run(self, symbol: str) -> None:
        orderbooks: List[OrderBookSnapshot] = list(
            self.provider.iter_orderbooks(symbol)
        )
        trades: List[TradePrint] = list(self.provider.iter_trades(symbol))

        # Merge two event streams by timestamp
        events: List[Dict] = []
        for ob in orderbooks:
            events.append({"ts": ob.ts, "type": "ob", "data": ob})
        for tr in trades:
            events.append({"ts": tr.ts, "type": "tr", "data": tr})

        events.sort(key=lambda e: e["ts"])

        for event in events:
            if event["type"] == "ob":
                await self.strategy.on_orderbook_event(event["data"])
            else:
                await self.strategy.on_trade_event(event["data"])

        print(f"Backtest finished for {symbol}. Events processed: {len(events)}")


async def main_async() -> None:
    settings = Settings()
    provider = DummyHistoricalProvider(symbol=settings.SYMBOL)
    runner = BacktestRunner(provider=provider, settings=settings)
    await runner.run(symbol=settings.SYMBOL)


def main() -> None:
    asyncio.run(main_async())


if __name__ == "__main__":
    main()


