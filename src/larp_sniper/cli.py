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
from .paper import PaperBroker
from .risk import RiskManager
from .strategy import SniperStrategy

console = Console()


async def run(settings: Settings) -> None:
    feed = PumpPortalFeed(settings.pumpportal_ws_url)
    strategy = SniperStrategy(settings)
    risk = RiskManager(settings)
    broker = PaperBroker(settings)
    tokens: dict[str, TokenLaunch] = {}
    stats: dict[str, CandidateStats] = {}
    entered: set[str] = set()
    console.print("[bold green]LarpSniper AI[/bold green] — PAPER MODE")
    console.print("Live public feed; paper fills only. No signing or transaction broadcast.")
    async for event in feed.events():
        kind = str(event.get("txType") or event.get("type") or "").lower()
        mint = event.get("mint")
        if not isinstance(mint, str):
            continue
        now = datetime.now(timezone.utc)
        if kind in {"create", "newtoken", "new_token"} or ("name" in event and "symbol" in event):
            try:
                token = TokenLaunch(
                    mint=mint, name=str(event.get("name", "")), symbol=str(event.get("symbol", "")),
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
            stats[mint] = CandidateStats(mint=mint, first_seen=now,
                v_sol_in_bonding_curve=token.v_sol_in_bonding_curve,
                v_tokens_in_bonding_curve=token.v_tokens_in_bonding_curve)
            broker.record({"event": "launch", "mint": mint, "symbol": token.symbol,
                           "market_cap_sol": token.market_cap_sol})
            console.print(f"[cyan]NEW[/cyan] {token.symbol or mint[:8]} {mint}")
            continue
        if mint not in tokens:
            continue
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
        broker.record({"event": "trade_tick", "mint": mint, "tx_type": kind,
                       "sol_amount": sol_amount, "token_amount": token_amount,
                       "market_cap_sol": current.last_price_market_cap_sol,
                       "v_sol_in_bonding_curve": current.v_sol_in_bonding_curve,
                       "v_tokens_in_bonding_curve": current.v_tokens_in_bonding_curve})
        decision = strategy.evaluate(tokens[mint], current)
        broker.record_candidate(mint, decision.reason, decision.accepted, decision.score)
        # PumpPortal's public stream does not provide verified holder distribution.
        # Missing creator concentration therefore blocks entries rather than guessing.
        if decision.accepted and mint not in entered:
            gate = risk.authorize_entry(time.monotonic(), settings.risk_max_trade_sol)
            price = sol_amount / token_amount if token_amount > 0 else 0.0
            if gate.allowed and price > 0:
                result = broker.simulate_buy(mint, gate.allocation_sol, price)
                console.print(f"[green]PAPER[/green] {tokens[mint].symbol}: "
                              f"score={decision.score:.1f} {result}")
                if result["ok"]:
                    risk.record_entry(time.monotonic())
                    entered.add(mint)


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
