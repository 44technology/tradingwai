import asyncio

from backend.core.config import Settings
from backend.data.ingestion import BinanceIngestionService
from backend.data.collector import DataCollector
from backend.ai.probability_service import ProbabilityModel
from backend.liquidity.scanner import LiquidityScanner
from backend.features.builder import FeatureBuilder
from backend.strategy.phase1_strategy import Phase1Strategy
from backend.risk.engine import RiskEngine
from backend.execution.engine import ExecutionEngine


async def main() -> None:
    settings = Settings()

    # Core components
    data_collector = DataCollector(settings=settings)
    probability_model = ProbabilityModel()
    liquidity_scanner = LiquidityScanner()
    feature_builder = FeatureBuilder()
    risk_engine = RiskEngine(settings=settings)
    execution_engine = ExecutionEngine(settings=settings)
    strategy = Phase1Strategy(
        liquidity_scanner=liquidity_scanner,
        feature_builder=feature_builder,
        risk_engine=risk_engine,
        execution_engine=execution_engine,
        settings=settings,
        data_collector=data_collector,
        probability_model=probability_model,
    )

    # Ingestion (Phase 1: single symbol example)
    ingestion = BinanceIngestionService(
        symbols=[settings.SYMBOL],
        on_orderbook=strategy.on_orderbook_event,
        on_trade=strategy.on_trade_event,
    )

    await ingestion.run()


if __name__ == "__main__":
    asyncio.run(main())

