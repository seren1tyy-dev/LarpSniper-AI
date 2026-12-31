from datetime import datetime, timezone

from larp_sniper.config import Settings
from larp_sniper.models import CandidateStats, TokenLaunch
from larp_sniper.strategy import SniperStrategy


def test_score_requires_curve_liquidity_and_creator_data():
    strategy = SniperStrategy(Settings())
    token = TokenLaunch(mint="B" * 32, created_at=datetime.now(timezone.utc), market_cap_sol=10)
    stats = CandidateStats(mint=token.mint, buys=10, buy_volume_sol=3)
    decision = strategy.evaluate(token, stats)
    assert not decision.accepted
    assert "unavailable" in decision.reason


def test_score_rewards_broad_positive_flow():
    strategy = SniperStrategy(Settings())
    token = TokenLaunch(mint="B" * 32, created_at=datetime.now(timezone.utc), market_cap_sol=10)
    stats = CandidateStats(
        mint=token.mint,
        buys=12,
        sells=1,
        buy_volume_sol=3,
        sell_volume_sol=0.1,
        unique_traders={str(i) for i in range(12)},
        creator_holding_pct=2,
        top10_holding_pct=42,
        v_sol_in_bonding_curve=30,
    )
    score, _ = strategy.score(token, stats)
    assert score > 70
