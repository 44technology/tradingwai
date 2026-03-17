from dataclasses import dataclass
from enum import Enum
from typing import List, Literal


class Side(str, Enum):
    BUY = "BUY"
    SELL = "SELL"


@dataclass
class OrderBookLevel:
    price: float
    size: float


@dataclass
class OrderBookSnapshot:
    symbol: str
    bids: List[OrderBookLevel]
    asks: List[OrderBookLevel]
    ts: float  # exchange timestamp


@dataclass
class TradePrint:
    symbol: str
    price: float
    size: float
    side: Side  # aggressor side
    ts: float


class ZoneType(str, Enum):
    LIQUIDITY_CLUSTER = "liquidity_cluster"
    THIN_LIQUIDITY = "thin_liquidity"
    STOP_HUNT = "stop_hunt"


@dataclass
class LiquidityZone:
    symbol: str
    zone_type: ZoneType
    price_low: float
    price_high: float
    score: float
    ts: float


@dataclass
class FeatureState:
    symbol: str
    ts: float
    mid_price: float
    orderbook_imbalance: float
    volume_delta_5s: float
    liquidity_distance: float
    volatility_regime: Literal["low", "medium", "high"]
    absorption_score: float
    momentum_decay: float

