import json
import statistics
from pathlib import Path

from rich.console import Console

from .config import Settings

console = Console()


def _percentile(values: list[float], percentile: float) -> float:
    if not values:
        return 0.0
    ordered = sorted(values)
    index = min(len(ordered) - 1, max(0, int(len(ordered) * percentile)))
    return ordered[index]


def run_backtest(path: str, settings: Settings) -> None:
    """Replay captured events; report only observed fills and measured pipeline timings."""
    del settings
    rows = []
    for line_no, line in enumerate(Path(path).read_text(encoding="utf-8").splitlines(), 1):
        if not line.strip():
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError as exc:
            console.print(f"[yellow]Skipping invalid line {line_no}: {exc}[/yellow]")
    fills = [row for row in rows if row.get("event") == "paper_fill"]
    sells = [row for row in rows if row.get("event") == "paper_sell"]
    rejects = [row for row in rows if row.get("event") == "paper_reject"]
    pipeline = [float(row.get("latency_ms", 0)) for row in rows
                if row.get("event") == "pipeline_metric"]
    execution = [float(row.get("latency_ms", 0)) for row in fills + sells + rejects]
    closed = [row for row in rows if row.get("event") == "position_closed"]
    realized = sum(float(row.get("pnl_sol", 0)) for row in closed)
    console.print("[bold]LarpSniper integrated replay report[/bold]")
    console.print(
        f"Events: {len(rows)} | buy fills: {len(fills)} | sell fills: {len(sells)} "
        f"| rejects: {len(rejects)}"
    )
    success_rate = (len(fills) + len(sells)) / max(
        1, len(fills) + len(sells) + len(rejects)
    )
    console.print(f"Execution success rate: {success_rate:.1%}")
    console.print(f"Measured execution p95: {_percentile(execution, .95):.3f} ms")
    if pipeline:
        console.print(
            f"Integrated event pipeline n={len(pipeline)} "
            f"mean={statistics.fmean(pipeline):.3f} ms "
            f"p95={_percentile(pipeline, .95):.3f} ms "
            f"p99={_percentile(pipeline, .99):.3f} ms"
        )
    else:
        console.print("Integrated pipeline latency: no pipeline_metric events in journal.")
    if closed:
        console.print(f"Observed paper realized P&L: {realized:+.6f} SOL")
    else:
        console.print("Realized P&L: unavailable — no position_closed events recorded.")
    console.print(
        "This is a replay of captured observations, not a validated historical profitability test."
    )
