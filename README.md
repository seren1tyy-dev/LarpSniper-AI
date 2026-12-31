# LarpSniper AI

A latency-conscious Pump.fun launch monitor and rule-based sniper research engine.

> **Default mode is paper trading.** This repository does not enable live signing or submit mainnet trades. Never put a seed phrase or private key in source code, issues, logs, or GitHub Actions.

## Current scope

- Async PumpPortal WebSocket client for new-token events, reconnect with bounded exponential backoff, ping/health tracking.
- Typed token/event models and a normalized feed interface.
- Deterministic sniper filter with configurable age, market-cap, buy-flow and creator concentration gates (unknown data fails closed).
- Risk engine with per-trade budget, open-position cap, daily loss stop and cooldown.
- Paper broker with fee/slippage assumptions, position accounting and an append-only JSONL event journal.
- CLI status/config validation and unit tests.

## Quick start

Requires Python 3.12+.

```bash
python -m venv .venv
# Windows: .venv\\Scripts\\activate
# macOS/Linux: source .venv/bin/activate
pip install -e ".[dev]"
python -m larp_sniper --check-config
python -m larp_sniper
```

The monitor connects to PumpPortal's public data WebSocket. The paper engine records candidates and simulated decisions; it does not broadcast transactions.

## Configuration

Copy `.env.example` to `.env`. Tune thresholds only after replay/backtesting. Defaults are deliberately conservative.

| Setting | Meaning |
|---|---|
| `SNIPER_MAX_TOKEN_AGE_SECONDS` | Maximum token age accepted |
| `SNIPER_MIN_BUYS` | Minimum observed buys |
| `SNIPER_MIN_BUY_SOL` | Minimum aggregate buy flow in SOL |
| `RISK_MAX_TRADE_SOL` | Maximum simulated allocation |
| `RISK_MAX_OPEN_POSITIONS` | Concurrent paper positions |
| `RISK_DAILY_LOSS_LIMIT_SOL` | Stop opening positions after this loss |
| `PAPER_SLIPPAGE_BPS` | Simulated slippage in basis points |
| `PAPER_FEE_BPS` | Fee assumption in basis points |

## Architecture

`feed -> normalizer -> strategy -> risk gate -> paper broker -> journal`

The feed is isolated from strategy and execution so a different compliant data provider can be added without changing decision logic. The first implementation intentionally avoids undocumented private endpoints and respects provider rate limits.

## Performance work

The hot path is event-driven and asyncio-based: no polling loop per token, no blocking network calls, bounded reconnect delay, and O(1) candidate state updates. Benchmark before claiming latency numbers. Production deployment should use a low-latency RPC/data provider, regional proximity, persistent metrics, and replay tests.

## Safety and limitations

- Paper mode only; there is no live order executor or private-key handling.
- On-chain token metadata is incomplete at launch. Missing safety signals are treated as unknown, not as safe.
- Creator/holder concentration checks require a trusted enriched data source; this starter does not fabricate those values.
- Simulated fills are not equivalent to real execution. Fees, priority fees, MEV, failed transactions, bonding-curve movement and network congestion can materially change outcomes.
- Memecoin trading can result in a total loss. This is engineering software, not investment advice.

## Development

```bash
ruff check .
ruff format --check .
pytest
```

MIT license.
