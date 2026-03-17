from collections import deque
from typing import Deque, List

from backend.core.models import LiquidityZone, OrderBookSnapshot, ZoneType


class LiquidityScanner:
    """
    Phase 1 quant logic skeleton for detecting:
    - liquidity clusters
    - thin liquidity zones
    - basic stop-hunt style zones (very naive)
    """

    def __init__(
        self,
        max_history: int = 200,
        cluster_threshold: float = 3.0,
        thin_threshold: float = 0.3,
    ) -> None:
        self.max_history = max_history
        self.cluster_threshold = cluster_threshold
        self.thin_threshold = thin_threshold
        self.history: Deque[OrderBookSnapshot] = deque(maxlen=max_history)

    def on_orderbook(self, snapshot: OrderBookSnapshot) -> List[LiquidityZone]:
        self.history.append(snapshot)
        return self._detect_zones(snapshot)

    def _detect_zones(self, snapshot: OrderBookSnapshot) -> List[LiquidityZone]:
        zones: List[LiquidityZone] = []

        total_bid = sum(level.size for level in snapshot.bids)
        total_ask = sum(level.size for level in snapshot.asks)
        avg_depth = (total_bid + total_ask) / max(
            len(snapshot.bids) + len(snapshot.asks), 1
        )

        if avg_depth <= 0:
            return zones

        # Very simple cluster and thin detection
        for side_levels, zone_type in (
            (snapshot.bids, ZoneType.LIQUIDITY_CLUSTER),
            (snapshot.asks, ZoneType.LIQUIDITY_CLUSTER),
        ):
            for level in side_levels:
                ratio = level.size / avg_depth
                if ratio >= self.cluster_threshold:
                    zones.append(
                        LiquidityZone(
                            symbol=snapshot.symbol,
                            zone_type=zone_type,
                            price_low=level.price,
                            price_high=level.price,
                            score=ratio,
                            ts=snapshot.ts,
                        )
                    )

        for side_levels, zone_type in (
            (snapshot.bids, ZoneType.THIN_LIQUIDITY),
            (snapshot.asks, ZoneType.THIN_LIQUIDITY),
        ):
            for level in side_levels:
                ratio = level.size / avg_depth
                if ratio <= self.thin_threshold:
                    zones.append(
                        LiquidityZone(
                            symbol=snapshot.symbol,
                            zone_type=zone_type,
                            price_low=level.price,
                            price_high=level.price,
                            score=1.0 - ratio,
                            ts=snapshot.ts,
                        )
                    )

        return zones

