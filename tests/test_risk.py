import json
from datetime import datetime, timezone

import pytest
from pydantic import ValidationError

from larp_sniper.config import Settings
from larp_sniper.risk import RiskManager


def test_caps_allocation_and_limits_positions():
    settings = Settings(risk_max_trade_sol=0.5, risk_max_open_positions=1)
    risk = RiskManager(settings)
    decision = risk.authorize_entry(100.0, 0.8)
    assert decision.allowed and decision.allocation_sol == 0.5
    risk.record_entry(100.0)
    assert not risk.authorize_entry(200.0, 0.01).allowed


def test_rejects_non_finite_entry_inputs():
    risk = RiskManager(Settings())
    assert not risk.authorize_entry(100.0, float("nan")).allowed
    assert not risk.authorize_entry(float("inf"), 0.1).allowed


def test_config_rejects_risk_limits_above_user_caps():
    with pytest.raises(ValidationError):
        Settings(risk_max_trade_sol=0.51)
    with pytest.raises(ValidationError):
        Settings(risk_daily_loss_limit_sol=0.11)


def test_daily_loss_limit_stops_new_entries():
    settings = Settings(risk_daily_loss_limit_sol=0.1)
    risk = RiskManager(settings)
    risk.state.realized_pnl_sol = -0.1
    assert not risk.authorize_entry(100.0, 0.01).allowed


def test_non_finite_journal_pnl_cannot_bypass_daily_loss_guard(tmp_path):
    journal = tmp_path / "events.jsonl"
    event = {
        "event": "position_closed",
        "ts": datetime.now(timezone.utc).isoformat(),
        "pnl_sol": float("nan"),
    }
    journal.write_text(json.dumps(event) + "\n", encoding="utf-8")
    risk = RiskManager(Settings(journal_path=str(journal), risk_daily_loss_limit_sol=0.1))
    assert risk.state.realized_pnl_sol == 0.0


def test_daily_loss_is_restored_from_journal(tmp_path):
    journal = tmp_path / "events.jsonl"
    journal.write_text(
        json.dumps(
            {
                "event": "position_closed",
                "ts": datetime.now(timezone.utc).isoformat(),
                "pnl_sol": -0.1,
            }
        )
        + "\n",
        encoding="utf-8",
    )
    risk = RiskManager(Settings(journal_path=str(journal), risk_daily_loss_limit_sol=0.1))
    assert risk.state.realized_pnl_sol == -0.1
    assert not risk.authorize_entry(100.0, 0.01).allowed


def test_daily_journal_overflow_does_not_poison_risk_state(tmp_path):
    journal = tmp_path / "events.jsonl"
    now = datetime.now(timezone.utc).isoformat()
    events = [
        {"event": "position_closed", "ts": now, "pnl_sol": 1.7e308},
        {"event": "position_closed", "ts": now, "pnl_sol": 1.7e308},
    ]
    journal.write_text("\\n".join(json.dumps(item) for item in events), encoding="utf-8")
    risk = RiskManager(Settings(journal_path=str(journal), risk_daily_loss_limit_sol=0.1))
    assert risk.state.realized_pnl_sol == 1.7e308
