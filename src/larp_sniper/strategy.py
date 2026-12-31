from datetime import datetime, timezone
from dataclasses import dataclass

from .config import Settings
from .models import CandidateStats, TokenLaunch


@dataclass(frozen=True)
class Decision:
    accepted: bool
    reason: str


class SniperStrategy:
    """Fail-closed launch filter. It never interprets missing data as a safe signal."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def evaluate(self, token: TokenLaunch, stats: CandidateStats) -> Decision:
        age = (datetime.now(timezone.utc) - token.created_at).total_seconds()
        if age < -5:
            return Decision(False, "token timestamp is in the future")
        if age > self.settings.sniper_max_token_age_seconds:
            return Decision(False, "launch is outside configured age window")
        if stats.buys < self.settings.sniper_min_buys:
            return Decision(False, "insufficient observed buys")
        if stats.buy_volume_sol < self.settings.sniper_min_buy_sol:
            return Decision(False, "buy flow below threshold")
        if stats.creator_holding_pct is None:
            return Decision(False, "creator concentration unavailable")
        if stats.creator_holding_pct > self.settings.sniper_max_creator_holding_pct:
            return Decision(False, "creator concentration exceeds limit")
        if token.market_cap_sol is None or token.market_cap_sol <= 0:
            return Decision(False, "market cap unavailable")
        return Decision(True, "all configured filters passed")
