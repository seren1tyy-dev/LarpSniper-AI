from larp_sniper.config import Settings
from larp_sniper.risk import RiskManager


def test_caps_allocation_and_limits_positions():
    settings = Settings(risk_max_trade_sol=0.05, risk_max_open_positions=1)
    risk = RiskManager(settings)
    decision = risk.authorize_entry(100.0, 0.5)
    assert decision.allowed and decision.allocation_sol == 0.05
    risk.record_entry(100.0)
    assert not risk.authorize_entry(200.0, 0.01).allowed


def test_daily_loss_limit_stops_new_entries():
    settings = Settings(risk_daily_loss_limit_sol=0.1)
    risk = RiskManager(settings)
    risk.state.realized_pnl_sol = -0.1
    assert not risk.authorize_entry(100.0, 0.01).allowed
