import argparse
import asyncio
import logging
import time
from datetime import datetime, timezone

from rich.console import Console
from rich.logging import RichHandler

from .config import Settings
from .feed import PumpPortalFeed
from .models import CandidateStats, TokenLaunch
from .onchain import SolanaHolderEnricher
from .paper import PaperBroker
from .positions import PositionManager
from .risk import RiskManager
from .strategy import SniperStrategy

console = Console()


async def run(settings: Settings) -> None:
    feed = PumpPortalFeed(settings.pumpportal_ws_url)
    strategy = SniperStrategy(settings)
    risk = RiskManager(settings)
    broker = PaperBroker(settings)
    positions = PositionManager(
        take_profit_pct=settings.paper_take_profit_pct,
        stop_loss_pct=settings.paper_stop_loss_pct,
        trailing_stop_pct=settings.paper_trailing_stop_pct,
        max_hold_seconds=settings.paper_max_hold_seconds,
    )
    enricher = SolanaHolderEnricher(
        settings.solana_rpc_url,
        timeout=settings.onchain_rpc_timeout_seconds,
        max_age_seconds=settings.onchain_snapshot_max_age_seconds,
    )
    tokens: dict[str, TokenLaunch] = {}
    stats: dict[str, CandidateStats] = {}
    entered: set[str] = set()
    enrichment_tasks: dict[str, asyncio.Task] = {}
    latency_samples: list[float] = []
    console.print("[bold green]LarpSniper AI[/bold green] — PAPER MODE")
    console.print("Live public feed; paper fills only. No signing or transaction broadcast.")
    try:
        async for event in feed.events():
            pipeline_started = time.perf_counter()
            kind = str(event.get("txType") or event.get("type") or "").lower()
            mint = event.get("mint")
            if not isinstance(mint, str):
                continue
            now = datetime.now(timezone.utc)
            is_launch = kind in {"create", "newtoken", "new_token"} or (
                "name" in event and "symbol" in event
            )
            if is_launch:
                try:
                    token = TokenLaunch(
                        mint=mint,
                        name=str(event.get("name", "")),
                        symbol=str(event.get("symbol", "")),
                        creator=str(event.get("traderPublicKey", event.get("creator", ""))),
                        uri=str(event.get("uri", "")),
                        market_cap_sol=event.get("marketCapSol"),
                        v_sol_in_bonding_curve=event.get("vSolInBondingCurve"),
                        v_tokens_in_bonding_curve=event.get("vTokensInBondingCurve"),
                        created_at=now,
                    )
                except Exception as exc:
                    logging.debug("Invalid launch: %s", exc)
                    continue
                tokens[mint] = token
                stats[mint] = CandidateStats(
                    mint=mint,
                    first_seen=now,
                    v_sol_in_bonding_curve=token.v_sol_in_bonding_curve,
                    v_tokens_in_bonding_curve=token.v_tokens_in_bonding_curve,
                )
                if token.creator:
                    enrichment_tasks[mint] = asyncio.create_task(
                        enricher.snapshot(mint, token.creator), name=f"holder-{mint[:8]}"
                    )
                broker.record(
                    {
                        "event": "launch",
                        "mint": mint,
                        "symbol": token.symbol,
                        "market_cap_sol": token.market_cap_sol,
                    }
                )
                console.print(f"[cyan]NEW[/cyan] {token.symbol or mint[:8]} {mint}")
                continue
            if mint not in tokens:
                continue

            # Harvest RPC results without blocking the websocket receive loop.
            task = enrichment_tasks.get(mint)
            if task is not None and task.done():
                try:
                    snapshot = task.result()
                    stats[mint].creator_holding_pct = snapshot.creator_pct
                    stats[mint].top10_holding_pct = snapshot.top10_pct
                    broker.record(
                        {
                            "event": "holder_snapshot",
                            "mint": mint,
                            "creator_pct": snapshot.creator_pct,
                            "top10_pct": snapshot.top10_pct,
                            "slot": snapshot.slot,
                            "fetched_at": snapshot.fetched_at,
                        }
                    )
                except Exception as exc:
                    broker.record(
                        {"event": "holder_snapshot_failed", "mint": mint, "reason": str(exc)[:180]}
                    )
                finally:
                    enrichment_tasks.pop(mint, None)

            current = stats[mint]
            sol_amount = _number(event.get("solAmount"))
            token_amount = _number(event.get("tokenAmount"))
            if kind == "buy":
                current.buys += 1
                current.buy_volume_sol += sol_amount
            elif kind == "sell":
                current.sells += 1
                current.sell_volume_sol += sol_amount
            trader = event.get("traderPublicKey")
            if isinstance(trader, str) and trader:
                current.unique_traders.add(trader)
            current.last_price_market_cap_sol = _number(event.get("marketCapSol")) or None
            current.v_sol_in_bonding_curve = _number(event.get("vSolInBondingCurve")) or None
            current.v_tokens_in_bonding_curve = _number(event.get("vTokensInBondingCurve")) or None
            price = sol_amount / token_amount if token_amount > 0 else 0.0
            broker.record(
                {
                    "event": "trade_tick",
                    "mint": mint,
                    "tx_type": kind,
                    "sol_amount": sol_amount,
                    "token_amount": token_amount,
                    "market_cap_sol": current.last_price_market_cap_sol,
                    "v_sol_in_bonding_curve": current.v_sol_in_bonding_curve,
                    "v_tokens_in_bonding_curve": current.v_tokens_in_bonding_curve,
                }
            )

            # Every fresh trade marks open positions and may trigger an automatic paper exit.
            if mint in positions.open and price > 0:
                exit_reason = positions.evaluate(mint, price, now)
                if exit_reason:
                    position = positions.open[mint]
                    sale = broker.simulate_sell(mint, position.tokens, price)
                    if sale["ok"]:
                        closed = positions.close(
                            mint,
                            price,
                            fee_bps=settings.paper_fee_bps,
                            slippage_bps=settings.paper_slippage_bps,
                            reason=exit_reason,
                        )
                        risk.record_exit(closed["pnl_sol"])
                        broker.record(
                            {
                                "event": "position_closed",
                                **closed,
                                "paper_balance_sol": broker.balance_sol,
                            }
                        )
                        console.print(
                            f"[yellow]EXIT[/yellow] {tokens[mint].symbol}: "
                            f"{exit_reason} P&L={closed['pnl_sol']:+.5f} SOL"
                        )

            decision = strategy.evaluate(tokens[mint], current)
            broker.record_candidate(mint, decision.reason, decision.accepted, decision.score)
            if decision.accepted and mint not in entered:
                gate = risk.authorize_entry(time.monotonic(), settings.risk_max_trade_sol)
                if gate.allowed and price > 0:
                    result = broker.simulate_buy(mint, gate.allocation_sol, price)
                    if result["ok"]:
                        positions.add(
                            mint, result["tokens"], result["effective_price"], result["spent_sol"]
                        )
                        risk.record_entry(time.monotonic())
                        entered.add(mint)
                        broker.record(
                            {
                                "event": "position_opened",
                                "mint": mint,
                                "tokens": result["tokens"],
                                "entry_price": result["effective_price"],
                                "cost_sol": result["spent_sol"],
                            }
                        )
                        console.print(
                            f"[green]PAPER BUY[/green] {tokens[mint].symbol}: "
                            f"score={decision.score:.1f}"
                        )
            latency_ms = (time.perf_counter() - pipeline_started) * 1000
            latency_samples.append(latency_ms)
            if len(latency_samples) > 5000:
                del latency_samples[:1000]
            broker.record({"event": "pipeline_metric", "mint": mint, "latency_ms": latency_ms})
    finally:
        for task in enrichment_tasks.values():
            task.cancel()
        if enrichment_tasks:
            await asyncio.gather(*enrichment_tasks.values(), return_exceptions=True)
        if latency_samples:
            ordered = sorted(latency_samples)
            p95 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))]
            p99 = ordered[min(len(ordered) - 1, int(len(ordered) * 0.99))]
            console.print(
                f"[bold]Pipeline latency[/bold] n={len(ordered)} p95={p95:.3f}ms p99={p99:.3f}ms"
            )


def _number(value) -> float:
    try:
        number = float(value)
        return number if number >= 0 else 0.0
    except (TypeError, ValueError):
        return 0.0


def main() -> None:
    parser = argparse.ArgumentParser(description="LarpSniper AI")
    parser.add_argument("--check-config", action="store_true")
    parser.add_argument("--backtest", metavar="JSONL")
    parser.add_argument("--dashboard", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, handlers=[RichHandler()])
    settings = Settings()
    if args.check_config:
        console.print("[green]Configuration valid. Trading mode: PAPER ONLY.[/green]")
        return
    if args.backtest:
        from .backtest import run_backtest

        run_backtest(args.backtest, settings)
        return
    if args.dashboard:
        from .dashboard import launch

        launch(settings)
        return
    try:
        asyncio.run(run(settings))
    except KeyboardInterrupt:
        console.print("\nStopped.")
