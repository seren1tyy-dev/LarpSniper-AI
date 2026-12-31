import json
from collections import defaultdict
from datetime import datetime, timezone
from pathlib import Path

from rich.console import Console

from .config import Settings

console = Console()


def run_backtest(path: str, settings: Settings) -> None:
    """Replay recorded paper candidate/fill JSONL; no synthetic historical prices."""
    rows = []
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            console.print(f"[yellow]Skipping invalid line {line_no}: {exc}[/yellow]")
    fills = [row for row in rows if row.get("event") == "paper_fill"]
    rejects = [row for row in rows if row.get("event") == "paper_reject"]
    latencies = sorted(float(row.get("latency_ms", 0)) for row in fills + rejects)
    p95 = latencies[min(len(latencies) - 1, int(len(latencies) * .95))] if latencies else 0
    console.print("[bold]LarpSniper replay report[/bold]")
    console.print(f"Events: {len(rows)} | simulated fills: {len(fills)} | rejects: {len(rejects)}")
    console.print(f"Execution success rate: {len(fills) / max(1, len(fills) + len(rejects)):.1%}")
    console.print(f"Measured local simulation latency p95: {p95:.3f} ms")
    console.print("P&L: unavailable — this journal does not contain verified exit prices.")
