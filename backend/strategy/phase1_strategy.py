from typing import List, Optional

from backend.core.config import Settings
from backend.core.models import FeatureState, LiquidityZone, OrderBookSnapshot, TradePrint
from backend.ai.probability_service import ProbabilityModel
from backend.data.collector import DataCollector
from backend.execution.engine import ExecutionEngine
from backend.features.builder import FeatureBuilder
from backend.liquidity.scanner import LiquidityScanner
from backend.risk.engine import RiskEngine


class Phase1Strategy:
    """
    Non-AI, rule-based strategy for Phase 1.
    Uses:
    - liquidity zones from LiquidityScanner
    - orderbook + flow features from FeatureBuilder
    Simple idea:
    - Enter long when strong bid imbalance near a stop-hunt / liquidity zone after washout
    - (This is just a placeholder to be refined during research.)
    """

    def __init__(
        self,
        liquidity_scanner: LiquidityScanner,
        feature_builder: FeatureBuilder,
        risk_engine: RiskEngine,
        execution_engine: ExecutionEngine,
        settings: Settings,
        data_collector: Optional[DataCollector] = None,
        probability_model: Optional[ProbabilityModel] = None,
    ) -> None:
        self.liquidity_scanner = liquidity_scanner
        self.feature_builder = feature_builder
        self.risk_engine = risk_engine
        self.execution_engine = execution_engine
        self.settings = settings
        self.data_collector = data_collector
        self.probability_model = probability_model
        self._last_entry_ts: float | None = None

    async def on_orderbook_event(self, snapshot: OrderBookSnapshot) -> None:
        zones = self.liquidity_scanner.on_orderbook(snapshot)
        state = self.feature_builder.build_state(snapshot)
        if self.data_collector is not None:
            self.data_collector.record_state(state, zones)
        await self._maybe_trade(snapshot, state, zones)

    async def on_trade_event(self, trade: TradePrint) -> None:
        self.feature_builder.on_trade(trade)

    async def _maybe_trade(
        self,
        snapshot: OrderBookSnapshot,
        state: FeatureState,
        zones: List[LiquidityZone],
    ) -> None:
        # Example: very naive long condition
        if state.orderbook_imbalance <= 0:
            return

        if abs(state.volume_delta_5s) < 1.0:
            return

        # placeholder: always assume 1:2 RR
        rr_ratio = 2.0
        # stub EV calculation: in Phase 1 this is rule-based
        pseudo_ev = state.orderbook_imbalance * rr_ratio

        if pseudo_ev <= 0:
            return

        # Simple cooldown: avoid firing constantly in the same regime
        if self._last_entry_ts is not None:
            if snapshot.ts - self._last_entry_ts < 60.0:
                return

        # Phase 4: AI filtresi (varsa, candidate trade'i onaylar veya bloklar)
        if self.probability_model is not None and self.probability_model.is_loaded:
            p_up = self.probability_model.predict_p_up(state, zones) or 0.0
            # Basit filtre: p_up yeterince yüksek değilse trade alma
            if p_up < 0.55:
                return

        if not self.risk_engine.can_open_new_position(symbol=snapshot.symbol):
            return

        if self.data_collector is not None:
            self.data_collector.record_trade(
                state=state,
                zones=zones,
                direction="long",
                ev=pseudo_ev,
            )

        self.risk_engine.on_open_position(symbol=snapshot.symbol)
        self._last_entry_ts = snapshot.ts
        await self.execution_engine.open_position(symbol=snapshot.symbol, direction="long")

