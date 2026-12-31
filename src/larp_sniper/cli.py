import argparse
import asyncio
import logging
import time

from rich.console import Console
from rich.logging import RichHandler

from .config import Settings
from .feed import PumpPortalFeed
from .paper import PaperBroker
from .risk import RiskManager
from .strategy import SniperStrategy

console = Console()


async def run(settings: Settings) -> None:
    feed = PumpPortalFeed(settings.pumpportal_ws_url)
    strategy = SniperStrategy(settings)
    risk = RiskManager(settings)
    broker = PaperBroker(settings)
    console.print("[bold green]LarpSniper AI[/bold green] — PAPER MODE")
    console.print("Listening for new launches. No transactions will be signed or sent.")
    async for token in feed.launches():
        # A new-launch event alone is not enough to enter: enrichment is required.
        from .models import CandidateStats
        stats = CandidateStats(mint=token.mint)
        decision = strategy.evaluate(token, stats)
        broker.record_candidate(token.mint, decision.reason, decision.accepted)
        if decision.accepted:
            gate = risk.authorize_entry(time.monotonic(), settings.risk_max_trade_sol)
            console.print(f"{token.symbol or token.mint[:8]}: {gate.reason}")
            if gate.allowed:
                risk.record_entry(time.monotonic())


def main() -> None:
    parser = argparse.ArgumentParser(description="LarpSniper AI")
    parser.add_argument("--check-config", action="store_true")
    args = parser.parse_args()
    logging.basicConfig(level=logging.INFO, handlers=[RichHandler()])
    settings = Settings()
    if args.check_config:
        console.print("[green]Configuration valid. Trading mode: PAPER ONLY.[/green]")
        return
    try:
        asyncio.run(run(settings))
    except KeyboardInterrupt:
        console.print("\nStopped.")
