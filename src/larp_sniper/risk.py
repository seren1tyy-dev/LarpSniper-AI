from dataclasses import dataclass


@dataclass
class RiskState:
    open_positions: int = 0
    realized_pnl_sol: float = 0.0
    last_entry_monotonic: float = 0.0


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    allocation_sol: float
    reason: str


class RiskManager:
    def __init__(self, settings):
        self.settings = settings
        self.state = RiskState()

    def authorize_entry(self, now_monotonic: float, requested_sol: float) -> RiskDecision:
        if self.state.realized_pnl_sol <= -self.settings.risk_daily_loss_limit_sol:
            return RiskDecision(False, 0.0, "daily loss limit reached")
        if self.state.open_positions >= self.settings.risk_max_open_positions:
            return RiskDecision(False, 0.0, "maximum open positions reached")
        if now_monotonic - self.state.last_entry_monotonic < self.settings.risk_cooldown_seconds:
            return RiskDecision(False, 0.0, "entry cooldown active")
        allocation = min(requested_sol, self.settings.risk_max_trade_sol)
        if allocation <= 0:
            return RiskDecision(False, 0.0, "allocation must be positive")
        return RiskDecision(True, allocation, "risk checks passed")

    def record_entry(self, now_monotonic: float) -> None:
        self.state.open_positions += 1
        self.state.last_entry_monotonic = now_monotonic

    def record_exit(self, pnl_sol: float) -> None:
        self.state.open_positions = max(0, self.state.open_positions - 1)
        self.state.realized_pnl_sol += pnl_sol
