from collections import deque
from typing import Deque, Dict, List

import numpy as np

from backend.core.models import FeatureState, OrderBookSnapshot, Side, TradePrint


class FeatureBuilder:
    """
    Phase 1 feature engineering skeleton.
    Maintains short history of orderbook + trades to compute:
    - orderbook imbalance
    - volume delta (last 5 seconds)
    - simple volatility regime
    - dummy absorption / momentum proxies
    """

    def __init__(self, window_secs: float = 5.0) -> None:
        self.window_secs = window_secs
        self.trade_history: Dict[str, Deque[TradePrint]] = {}
        self.price_history: Dict[str, Deque[float]] = {}
        self.time_history: Dict[str, Deque[float]] = {}

    def _ensure_symbol(self, symbol: str) -> None:
        if symbol not in self.trade_history:
            self.trade_history[symbol] = deque()
            self.price_history[symbol] = deque()
            self.time_history[symbol] = deque()

    def on_trade(self, trade: TradePrint) -> None:
        self._ensure_symbol(trade.symbol)
        self.trade_history[trade.symbol].append(trade)

    def build_state(self, snapshot: OrderBookSnapshot) -> FeatureState:
        self._ensure_symbol(snapshot.symbol)

        # Orderbook imbalance
        bid_vol = sum(l.size for l in snapshot.bids)
        ask_vol = sum(l.size for l in snapshot.asks)
        denom = max(bid_vol + ask_vol, 1e-9)
        imbalance = (bid_vol - ask_vol) / denom

        # Volume delta last window
        trades = self.trade_history[snapshot.symbol]
        cutoff = snapshot.ts - self.window_secs
        buy_vol = 0.0
        sell_vol = 0.0
        while trades and trades[0].ts < cutoff:
            trades.popleft()
        for t in trades:
            if t.side == Side.BUY:
                buy_vol += t.size
            else:
                sell_vol += t.size
        volume_delta = buy_vol - sell_vol

        # Simple realized volatility regime
        mid = 0.0
        if snapshot.bids and snapshot.asks:
            best_bid = snapshot.bids[0].price
            best_ask = snapshot.asks[0].price
            mid = 0.5 * (best_bid + best_ask)

        prices = self.price_history[snapshot.symbol]
        times = self.time_history[snapshot.symbol]
        prices.append(mid)
        times.append(snapshot.ts)
        while times and times[0] < cutoff:
            times.popleft()
            prices.popleft()

        volatility_regime = "low"
        if len(prices) >= 2:
            rets = np.diff(np.log(np.array(prices)))
            vol = float(np.std(rets)) if len(rets) > 0 else 0.0
            if vol > 0.0007:
                volatility_regime = "high"
            elif vol > 0.0003:
                volatility_regime = "medium"

        # Placeholder absorption / momentum proxies
        absorption_score = max(0.0, min(1.0, abs(imbalance)))
        momentum_decay = 0.0

        return FeatureState(
            symbol=snapshot.symbol,
            ts=snapshot.ts,
            mid_price=mid,
            orderbook_imbalance=imbalance,
            volume_delta_5s=volume_delta,
            liquidity_distance=0.0,  # will be updated using liquidity zones later
            volatility_regime=volatility_regime,  # type: ignore[arg-type]
            absorption_score=absorption_score,
            momentum_decay=momentum_decay,
        )

