# LarpSniper AI

Async Pump.fun launch monitor, on-chain risk enrichment and paper-execution research terminal.

**Execution remains paper-only.** No private keys, wallet signing, or mainnet transaction broadcast are implemented.

## Features
- PumpPortal launch and per-mint trade streams.
- Solana RPC holder snapshot module using token supply, largest token accounts and creator-owned token accounts.
- Snapshot metadata includes fetch time and slot; RPC errors, incomplete data and stale snapshots must fail closed.
- Paper position lifecycle module with take-profit, stop-loss, trailing-stop and maximum holding-time rules.
- Realized SOL P&L after configurable fee and slippage assumptions.
- Reproducible scoring microbenchmarks reporting mean, median, p95 and p99 microseconds.
- JSONL parsing benchmark reporting rows/second.
- Dark read-only desktop monitor and captured-journal replay.

## Install
Python 3.12+:
```bash
python -m venv .venv
# Windows: .venv\\Scripts\\Activate.ps1
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
cp .env.example .env
larp-sniper --check-config
```

## Important integration status
The on-chain RPC and position lifecycle are implemented as isolated modules with tests, but are not yet wired into the live feed loop or dashboard. The RPC largest-account endpoint returns a bounded top-holder sample, not a complete holder census; it is not sufficient by itself to prove that creator-linked wallets or coordinated clusters are absent. Treat the result as a risk signal, never a safety guarantee. Public RPC rate limits and data lag also apply.

Backtesting currently replays captured JSONL records. Valid historical strategy P&L still requires timestamped, complete launch/exit observations and realistic fill assumptions. Microbenchmarks measure local Python scoring/parsing only, not websocket, RPC, transaction submission or confirmation latency.

## Commands
```bash
ruff check .
ruff format --check .
pytest
```

All amounts are SOL. Memecoin launches are exceptionally volatile and may lose their full value. This project makes no profitability claim.
