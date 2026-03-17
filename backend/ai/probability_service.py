import os
from typing import List, Optional

import numpy as np

from backend.core.models import FeatureState, LiquidityZone

try:
    import lightgbm as lgb  # type: ignore[import]
except Exception:
    lgb = None  # type: ignore[assignment]


class ProbabilityModel:
    """
    Online inference wrapper for the LightGBM model trained in label_and_train.py.

    Amaç:
    - FeatureState (+ optional zones) -> P(move_up | state)
    - Strateji için AI filtresi olarak kullanılmak.
    """

    def __init__(self, model_path: Optional[str] = None) -> None:
        default_path = os.path.join("models", "probability_lgbm.txt")
        self.model_path = model_path or default_path
        self._model = None

        # lightgbm veya model dosyası yoksa AI filtresi otomatik devre dışı kalır.
        if lgb is not None and os.path.exists(self.model_path):
            self._model = lgb.Booster(model_file=self.model_path)  # type: ignore[union-attr]

    @property
    def is_loaded(self) -> bool:
        return self._model is not None

    def _build_feature_vector(
        self,
        state: FeatureState,
        zones: List[LiquidityZone],
    ) -> np.ndarray:
        # Aynı feature seti: label_and_train.py içindeki ile uyumlu olmalı.
        vol_map = {"low": 0, "medium": 1, "high": 2}
        vol_enc = vol_map.get(state.volatility_regime, 0)

        features = [
            state.orderbook_imbalance,
            state.volume_delta_5s,
            state.liquidity_distance,
            state.absorption_score,
            state.momentum_decay,
            float(len(zones)),
            vol_enc,
        ]
        return np.asarray(features, dtype=float).reshape(1, -1)

    def predict_p_up(
        self,
        state: FeatureState,
        zones: List[LiquidityZone],
    ) -> Optional[float]:
        if self._model is None:
            return None

        x = self._build_feature_vector(state, zones)
        proba = self._model.predict(x)
        if isinstance(proba, np.ndarray):
            return float(proba[0])
        return float(proba)

