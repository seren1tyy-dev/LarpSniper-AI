from datetime import datetime, timedelta, timezone

from larp_sniper.config import Settings
from larp_sniper.models import CandidateStats, TokenLaunch
from larp_sniper.strategy import SniperStrategy


def token(**overrides):
    data = {"mint": "A" * 32, "created_at": datetime.now(timezone.utc), "market_cap_sol": 20}
    data.update(overrides)
    return TokenLaunch(**data)


def stats(**overrides):
    data = {
        "mint": "A" * 32,
        "buys": 5,
        "buy_volume_sol": 2,
        "creator_holding_pct": 4,
        "top10_holding_pct": 20,
        "v_sol_in_bonding_curve": 30,
    }
    data.update(overrides)
    return CandidateStats(**data)


def test_accepts_candidate_when_every_gate_passes():
    result = SniperStrategy(Settings()).evaluate(token(), stats())
    assert result.accepted


def test_rejects_missing_creator_data():
    result = SniperStrategy(Settings()).evaluate(token(), stats(creator_holding_pct=None))
    assert not result.accepted
    assert "unavailable" in result.reason


def test_rejects_old_token():
    old = token(created_at=datetime.now(timezone.utc) - timedelta(minutes=10))
    assert not SniperStrategy(Settings()).evaluate(old, stats()).accepted


def test_rejects_insufficient_buy_flow():
    assert not SniperStrategy(Settings()).evaluate(token(), stats(buys=0)).accepted


def test_rejects_excessive_top10_concentration():
    result = SniperStrategy(Settings()).evaluate(token(), stats(top10_holding_pct=81))
    assert not result.accepted
    assert "top-10 concentration" in result.reason
