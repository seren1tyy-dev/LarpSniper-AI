import json
import math
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass
class RiskState:
    open_positions: int = 0
    realized_pnl_sol: float = 0.0
    last_entry_monotonic: float = 0.0
    utc_day: str = ""


@dataclass(frozen=True)
class RiskDecision:
    allowed: bool
    allocation_sol: float
    reason: str


class RiskManager:
    def __init__(self, settings):
        self.settings = settings
        today = self._today()
        self.state = RiskState(realized_pnl_sol=self._load_daily_pnl(today), utc_day=today)

    @staticmethod
    def _today() -> str:
        return datetime.now(timezone.utc).date().isoformat()

    def _load_daily_pnl(self, today: str) -> float:
        journal = Path(self.settings.journal_path)
        if not journal.is_file():
            return 0.0
        total = 0.0
        try:
            for line in journal.read_text(encoding="utf-8").splitlines():
                try:
                    event = json.loads(line)
                    if event.get("event") != "position_closed":
                        continue
                    timestamp = datetime.fromisoformat(str(event.get("ts", "")))
                    pnl = float(event.get("pnl_sol", 0.0))
                    if timestamp.date().isoformat() == today and math.isfinite(pnl):
                        updated_total = total + pnl
                        if math.isfinite(updated_total):
                            total = updated_total
                except (ValueError, TypeError, json.JSONDecodeError):
                    continue
        except OSError:
            return 0.0
        return total

    def _roll_day(self) -> None:
        today = self._today()
        if today != self.state.utc_day:
            self.state.realized_pnl_sol = self._load_daily_pnl(today)
            self.state.utc_day = today

    def authorize_entry(self, now_monotonic: float, requested_sol: float) -> RiskDecision:
        self._roll_day()
        if not math.isfinite(now_monotonic) or not math.isfinite(requested_sol):
            return RiskDecision(False, 0.0, "risk inputs must be finite numbers")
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
        if not math.isfinite(pnl_sol):
            raise ValueError("realized PnL must be a finite number")
        self._roll_day()
        self.state.open_positions = max(0, self.state.open_positions - 1)
        self.state.realized_pnl_sol += pnl_sol
