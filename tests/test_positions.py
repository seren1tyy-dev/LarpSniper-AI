from datetime import datetime, timedelta, timezone

import pytest

from larp_sniper.positions import PositionManager


def test_position_take_profit_and_realized_pnl():
    manager = PositionManager(take_profit_pct=20, stop_loss_pct=10)
    manager.add("mint", tokens=100, entry_price=1, cost_sol=.1)
    assert manager.evaluate("mint", 1.21) == "take_profit"
    closed = manager.close("mint", 1.21, fee_bps=0, slippage_bps=0,
                           reason="take_profit")
    assert closed["pnl_sol"] == pytest.approx(0.021)
    assert not manager.open


def test_stop_loss_and_trailing_stop():
    manager = PositionManager(take_profit_pct=100, stop_loss_pct=20,
                              trailing_stop_pct=10)
    manager.add("mint", 10, 1, .1)
    assert manager.evaluate("mint", .79) == "stop_loss"
    manager.add("mint2", 10, 1, .1)
    assert manager.evaluate("mint2", 1.3) is None
    assert manager.evaluate("mint2", 1.15) == "trailing_stop"


def test_invalid_position_is_rejected():
    manager = PositionManager()
    with pytest.raises(ValueError):
        manager.add("mint", 0, 1, .1)
