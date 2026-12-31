# LarpSniper AI

Async Pump.fun launch monitor, Solana RPC concentration checks and paper-only position engine.

**Execution remains paper-only.** No private keys, wallet signing, or mainnet transaction broadcast are implemented.

## Risk limits and execution safety
- Maximum paper allocation per buy: 0.5 SOL (`RISK_MAX_TRADE_SOL`).
- Maximum realized daily loss: 0.1 SOL (`RISK_DAILY_LOSS_LIMIT_SOL`); the current UTC day's realized P&L is restored from the JSONL journal after restart.
- Reaching the loss limit blocks new entries. It does not force-close existing positions.
- Real wallet signing and transaction broadcast are not implemented; the engine remains paper-only.

## Integrated live pipeline
- PumpPortal launch and per-mint trade streams with reconnect handling.
- Non-blocking Solana RPC enrichment scheduled on token launch. It records supply, top-10 token-account concentration and creator-owned token-account balance.
- Creator and top-10 concentration thresholds are hard gates. Missing, stale or failed enrichment blocks entry.
- Trade events update open paper positions. Take-profit, stop-loss, trailing-stop and max-hold exits are simulated with fee and slippage assumptions.
- Closed positions record realized SOL P&L; risk state tracks open positions and cumulative realized loss.
- Each processed trade emits a `pipeline_metric` latency event. Replay reports mean, p95 and p99 event-processing latency.
- Microbenchmarks separately measure scoring and JSONL parsing.

## Important limits
A Solana RPC top-10 largest-account sample is not a complete holder census. It cannot reliably identify all creator-linked wallets, coordinated clusters, or beneficial ownership. Treat it as a concentration signal, not proof that a token is safe. Public RPC endpoints may rate-limit or lag; failed or missing snapshots fail closed. For stronger anti-rug analysis, configure a dedicated indexer/holder analytics provider and validate its coverage.

The position lifecycle is integrated into the live **paper** feed, but simulated exit fills depend on observed trade ticks and the simplified price estimate `solAmount / tokenAmount`. This is not a production-grade quote or execution model. Pipeline timings are local Python event-processing measurements; they exclude RPC round trips, network delay and chain confirmation. Historical profitability is not established by replaying paper journals.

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

## Run
```bash
larp-sniper
larp-sniper --backtest data/events.jsonl
larp-sniper --dashboard
```

## Quality checks
```bash
ruff check .
ruff format --check .
pytest
```

All amounts are SOL. Memecoin launches are exceptionally volatile and may lose their full value. This project makes no profitability claim.
