# LarpSniper AI

Async Pump.fun launch monitor, explainable scoring engine, and paper-execution research terminal.

**Paper mode only.** No wallet signing, private-key storage, or mainnet transaction broadcast is implemented.

## Features

- PumpPortal WebSocket: subscribe to new launches and dynamically subscribe to each mint's trade stream.
- Per-token buy/sell counts, SOL flow, unique trader count, market-cap observations and virtual bonding-curve reserves.
- Explainable 0–100 score with age, activity, buy flow, trader breadth, curve reserve and creator-concentration penalty.
- Fail-closed risk handling: unavailable creator/holder concentration is not treated as safe.
- Paper broker with fee/slippage assumptions, balance checks, execution latency and fill/reject counters.
- Append-only JSONL journal containing launches, trade ticks, candidate decisions and simulated fills.
- Native dark desktop monitor: `larp-sniper --dashboard`.
- Journal replay report: `larp-sniper --backtest data/events.jsonl`.
- GitHub Actions quality checks.

## Install

Python 3.12+:

```bash
python -m venv .venv
# Windows PowerShell: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
larp-sniper --check-config
larp-sniper
```

Open the desktop monitor in another terminal with `larp-sniper --dashboard`.

## Pipeline

`PumpPortal WebSocket -> launch registry -> per-mint trade subscription -> rolling metrics -> scoring -> risk gate -> paper fill simulator -> JSONL journal`

## Important data limitations

The public trade stream exposes trade/curve observations, not a complete independently verified holder-distribution snapshot. The strategy therefore refuses entry while creator concentration is unknown. A proper concentration/rug-risk gate needs a separate trusted on-chain account/holder enrichment service and must account for RPC lag, token accounts, creator-linked wallets and data freshness. This repository does not pretend that these checks already exist.

The feed is a live stream, not a guaranteed complete historical archive. Backtesting replays captured JSONL observations and reports execution-simulation statistics. It cannot infer profitable P&L without subsequent verified exit prices; the report explicitly marks P&L unavailable where those records do not exist.

## Execution and performance

Paper fills use observed per-trade price (SOL amount / token amount), configured fee and slippage assumptions. Latency is local simulator processing time, not network or chain confirmation latency. No profitability or production-latency claim is made. For serious benchmarking, record source receive timestamps, use a stable low-latency RPC/data source, and compare replayed decisions with confirmed on-chain fills.

## Configuration

See `.env.example`. All monetary values are SOL. Tune thresholds using recorded data, not intuition.

## Development

```bash
ruff check .
ruff format --check .
pytest
```

Memecoin launches are highly volatile and can lose their entire value. This is software for research and simulation, not investment advice.
