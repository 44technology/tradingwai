from dataclasses import dataclass

from backend.core.config import Settings


@dataclass
class AccountState:
    equity: float = 10000.0
    daily_pnl: float = 0.0
    open_risk: float = 0.0
    has_open_position: bool = False


class RiskEngine:
    """
    Phase 1 risk engine skeleton.
    In production this should integrate with real account balances and PnL.
    """

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.account = AccountState()

    def can_open_new_position(self, symbol: str) -> bool:
        # Max daily loss check
        if self.account.daily_pnl <= -self.settings.MAX_DAILY_LOSS * self.account.equity:
            return False

        # Already in a position (very simple 1-position model)
        if self.account.has_open_position:
            return False

        # Max risk per trade (placeholder: assume fixed risk)
        per_trade_risk = self.settings.MAX_RISK_PER_TRADE * self.account.equity
        if self.account.open_risk + per_trade_risk > self.settings.MAX_DAILY_LOSS * self.account.equity:
            return False

        return True

    def on_open_position(self, symbol: str) -> None:
        per_trade_risk = self.settings.MAX_RISK_PER_TRADE * self.account.equity
        self.account.open_risk += per_trade_risk
        self.account.has_open_position = True

    def on_close_position(self, symbol: str) -> None:
        # Very naive: reset all risk; in real usage, integrate actual PnL and sizing.
        self.account.open_risk = 0.0
        self.account.has_open_position = False

