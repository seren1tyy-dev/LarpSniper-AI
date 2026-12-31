"""Paper position lifecycle with deterministic exits and realized P&L."""

from dataclasses import dataclass
from datetime import datetime, timezone


@dataclass
class Position:
    mint: str
    tokens: float
    entry_price: float
    cost_sol: float
    opened_at: datetime
    peak_price: float


class PositionManager:
    def __init__(
        self,
        take_profit_pct: float = 35,
        stop_loss_pct: float = 20,
        trailing_stop_pct: float = 15,
        max_hold_seconds: int = 900,
    ):
        self.take_profit_pct = take_profit_pct
        self.stop_loss_pct = stop_loss_pct
        self.trailing_stop_pct = trailing_stop_pct
        self.max_hold_seconds = max_hold_seconds
        self.open: dict[str, Position] = {}
        self.closed: list[dict] = []

    def add(self, mint: str, tokens: float, entry_price: float, cost_sol: float) -> None:
        if mint in self.open or min(tokens, entry_price, cost_sol) <= 0:
            raise ValueError("invalid or duplicate position")
        self.open[mint] = Position(
            mint, tokens, entry_price, cost_sol, datetime.now(timezone.utc), entry_price
        )

    def evaluate(self, mint: str, price: float, now: datetime | None = None) -> str | None:
        position = self.open.get(mint)
        if position is None or price <= 0:
            return None
        now = now or datetime.now(timezone.utc)
        position.peak_price = max(position.peak_price, price)
        change = (price / position.entry_price - 1) * 100
        drawdown = (price / position.peak_price - 1) * 100
        age = (now - position.opened_at).total_seconds()
        if change >= self.take_profit_pct:
            return "take_profit"
        if change <= -self.stop_loss_pct:
            return "stop_loss"
        if drawdown <= -self.trailing_stop_pct and position.peak_price > position.entry_price:
            return "trailing_stop"
        if age >= self.max_hold_seconds:
            return "max_hold"
        return None

    def close(
        self,
        mint: str,
        exit_price: float,
        fee_bps: int = 100,
        slippage_bps: int = 150,
        reason: str = "manual",
    ) -> dict:
        position = self.open.pop(mint)
        effective = exit_price * (1 - slippage_bps / 10_000)
        proceeds = position.tokens * effective * (1 - fee_bps / 10_000)
        result = {
            "mint": mint,
            "reason": reason,
            "cost_sol": position.cost_sol,
            "proceeds_sol": proceeds,
            "pnl_sol": proceeds - position.cost_sol,
            "pnl_pct": (proceeds / position.cost_sol - 1) * 100,
            "exit_price": exit_price,
        }
        self.closed.append(result)
        return result
