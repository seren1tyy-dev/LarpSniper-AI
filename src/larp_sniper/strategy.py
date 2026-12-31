from dataclasses import dataclass
from datetime import datetime, timezone

from .config import Settings
from .models import CandidateStats, TokenLaunch


@dataclass(frozen=True)
class Decision:
    accepted: bool
    reason: str
    score: float


class SniperStrategy:
    """Explainable score; incomplete holder data always fails closed."""

    def __init__(self, settings: Settings):
        self.settings = settings

    def score(self, token: TokenLaunch, stats: CandidateStats) -> tuple[float, list[str]]:
        reasons: list[str] = []
        age = max(0.0, (datetime.now(timezone.utc) - token.created_at).total_seconds())
        if age > self.settings.sniper_max_token_age_seconds:
            return 0.0, ["launch outside age window"]
        if stats.v_sol_in_bonding_curve is None or stats.v_sol_in_bonding_curve <= 0:
            return 0.0, ["bonding-curve SOL reserve unavailable"]
        if stats.creator_holding_pct is None or stats.top10_holding_pct is None:
            return 0.0, ["holder concentration snapshot unavailable"]
        score = 0.0
        score += min(stats.buys / max(self.settings.sniper_min_buys * 2, 1), 1) * 20
        score += min(stats.buy_volume_sol / max(self.settings.sniper_min_buy_sol * 4, 0.01), 1) * 20
        score += min(len(stats.unique_traders) / 10, 1) * 15
        score += min(stats.v_sol_in_bonding_curve / 20, 1) * 20
        if stats.net_buy_flow_sol > 0:
            score += min(stats.net_buy_flow_sol / 5, 1) * 15
        score -= min(stats.creator_holding_pct / 20, 1) * 20
        score -= min(stats.top10_holding_pct / 100, 1) * 15
        if stats.sells > stats.buys:
            score -= 10
            reasons.append("sell count exceeds buy count")
        reasons.append(f"creator concentration {stats.creator_holding_pct:.1f}%")
        reasons.append(f"top-10 concentration {stats.top10_holding_pct:.1f}%")
        return round(max(0.0, min(100.0, score)), 2), reasons

    def evaluate(self, token: TokenLaunch, stats: CandidateStats) -> Decision:
        age = (datetime.now(timezone.utc) - token.created_at).total_seconds()
        if age < -5:
            return Decision(False, "token timestamp is in the future", 0.0)
        if age > self.settings.sniper_max_token_age_seconds:
            return Decision(False, "launch is outside configured age window", 0.0)
        if stats.buys < self.settings.sniper_min_buys:
            return Decision(False, "insufficient observed buys", 0.0)
        if stats.buy_volume_sol < self.settings.sniper_min_buy_sol:
            return Decision(False, "buy flow below threshold", 0.0)
        if stats.creator_holding_pct is None or stats.top10_holding_pct is None:
            return Decision(False, "holder concentration snapshot unavailable", 0.0)
        if stats.creator_holding_pct > self.settings.sniper_max_creator_holding_pct:
            return Decision(False, "creator concentration exceeds limit", 0.0)
        if stats.top10_holding_pct > self.settings.sniper_max_top10_holding_pct:
            return Decision(False, "top-10 concentration exceeds limit", 0.0)
        score, reasons = self.score(token, stats)
        if score < self.settings.sniper_min_score:
            return Decision(False, "; ".join(reasons) or "score below threshold", score)
        return Decision(True, "score and safety gates passed", score)
