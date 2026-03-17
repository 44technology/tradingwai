import csv
import os
from typing import List, Optional

from backend.core.config import Settings
from backend.core.models import FeatureState, LiquidityZone


class DataCollector:
    """
    Phase 2: Collect state -> outcome dataset.

    Artık iki dosya tutuyoruz:
    - state_log.csv  -> her orderbook snapshot'ta feature state
    - trade_log.csv  -> alınan trade'ler ve ilgili state özetleri
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or Settings()

        # State log
        self.state_path = self.settings.DATASET_PATH
        os.makedirs(os.path.dirname(self.state_path), exist_ok=True)

        self._state_fields = [
            "ts",
            "symbol",
            "mid_price",
            "orderbook_imbalance",
            "volume_delta_5s",
            "liquidity_distance",
            "volatility_regime",
            "absorption_score",
            "momentum_decay",
            "zones_count",
        ]

        if not os.path.exists(self.state_path):
            with open(self.state_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=self._state_fields)
                writer.writeheader()

        # Trade log
        self.trade_path = self.settings.TRADELOG_PATH
        os.makedirs(os.path.dirname(self.trade_path), exist_ok=True)

        self._trade_fields = [
            "ts",
            "symbol",
            "direction",
            "ev",
            "mid_price",
            "orderbook_imbalance",
            "volume_delta_5s",
            "liquidity_distance",
            "volatility_regime",
            "absorption_score",
            "momentum_decay",
            "zones_count",
        ]

        if not os.path.exists(self.trade_path):
            with open(self.trade_path, "w", newline="") as f:
                writer = csv.DictWriter(f, fieldnames=self._trade_fields)
                writer.writeheader()

    def record_state(self, state: FeatureState, zones: List[LiquidityZone]) -> None:
        row = {
            "ts": state.ts,
            "symbol": state.symbol,
            "mid_price": state.mid_price,
            "orderbook_imbalance": state.orderbook_imbalance,
            "volume_delta_5s": state.volume_delta_5s,
            "liquidity_distance": state.liquidity_distance,
            "volatility_regime": state.volatility_regime,
            "absorption_score": state.absorption_score,
            "momentum_decay": state.momentum_decay,
            "zones_count": len(zones),
        }

        with open(self.state_path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._state_fields)
            writer.writerow(row)

    def record_trade(
        self,
        state: FeatureState,
        zones: List[LiquidityZone],
        direction: str,
        ev: float,
    ) -> None:
        row = {
            "ts": state.ts,
            "symbol": state.symbol,
            "direction": direction,
            "ev": ev,
            "mid_price": state.mid_price,
            "orderbook_imbalance": state.orderbook_imbalance,
            "volume_delta_5s": state.volume_delta_5s,
            "liquidity_distance": state.liquidity_distance,
            "volatility_regime": state.volatility_regime,
            "absorption_score": state.absorption_score,
            "momentum_decay": state.momentum_decay,
            "zones_count": len(zones),
        }

        with open(self.trade_path, "a", newline="") as f:
            writer = csv.DictWriter(f, fieldnames=self._trade_fields)
            writer.writerow(row)

