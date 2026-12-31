import json

from larp_sniper.backtest import run_backtest
from larp_sniper.config import Settings


def test_backtest_replays_journal_without_claiming_pnl(tmp_path, capsys):
    journal = tmp_path / "events.jsonl"
    journal.write_text(json.dumps({"event": "paper_fill", "latency_ms": 1.2}) + "\n",
                       encoding="utf-8")
    run_backtest(str(journal), Settings())
    output = capsys.readouterr().out
    assert "simulated fills: 1" in output
    assert "P&L: unavailable" in output
