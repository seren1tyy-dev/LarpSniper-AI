import json
import time
from datetime import datetime, timezone
from pathlib import Path


class PaperBroker:
    """Deterministic fill simulator; never signs or broadcasts transactions."""

    def __init__(self, settings):
        self.settings = settings
        self.balance_sol = settings.paper_starting_balance_sol
        self.journal = Path(settings.journal_path)
        self.fills = 0
        self.failures = 0
        self.latencies_ms: list[float] = []

    def record(self, event: dict) -> None:
        self.journal.parent.mkdir(parents=True, exist_ok=True)
        payload = {"ts": datetime.now(timezone.utc).isoformat(), "mode": "paper", **event}
        with self.journal.open("a", encoding="utf-8") as handle:
            handle.write(json.dumps(payload, separators=(",", ":")) + "\n")

    def record_candidate(self, mint: str, reason: str, accepted: bool, score: float = 0) -> None:
        self.record(
            {
                "event": "candidate",
                "mint": mint,
                "accepted": accepted,
                "reason": reason,
                "score": score,
            }
        )

    def simulate_buy(self, mint: str, requested_sol: float, reference_price: float) -> dict:
        started = time.perf_counter()
        if requested_sol <= 0 or reference_price <= 0 or requested_sol > self.balance_sol:
            self.failures += 1
            result = {"ok": False, "reason": "invalid size, price or insufficient paper balance"}
        else:
            slip = self.settings.paper_slippage_bps / 10_000
            fee = self.settings.paper_fee_bps / 10_000
            effective_price = reference_price * (1 + slip)
            tokens = requested_sol * (1 - fee) / effective_price
            self.balance_sol -= requested_sol
            self.fills += 1
            result = {
                "ok": True,
                "mint": mint,
                "spent_sol": requested_sol,
                "reference_price": reference_price,
                "effective_price": effective_price,
                "slippage_bps": self.settings.paper_slippage_bps,
                "fee_bps": self.settings.paper_fee_bps,
                "tokens": tokens,
            }
        result["latency_ms"] = (time.perf_counter() - started) * 1000
        self.latencies_ms.append(result["latency_ms"])
        self.record({"event": "paper_fill" if result["ok"] else "paper_reject", **result})
        return result

    def simulate_sell(self, mint: str, tokens: float, reference_price: float) -> dict:
        started = time.perf_counter()
        if tokens <= 0 or reference_price <= 0:
            self.failures += 1
            result = {"ok": False, "reason": "invalid token amount or price"}
        else:
            slip = self.settings.paper_slippage_bps / 10_000
            fee = self.settings.paper_fee_bps / 10_000
            effective_price = reference_price * (1 - slip)
            proceeds = tokens * effective_price * (1 - fee)
            self.balance_sol += proceeds
            self.fills += 1
            result = {
                "ok": True,
                "mint": mint,
                "tokens": tokens,
                "reference_price": reference_price,
                "effective_price": effective_price,
                "proceeds_sol": proceeds,
                "slippage_bps": self.settings.paper_slippage_bps,
                "fee_bps": self.settings.paper_fee_bps,
            }
        result["latency_ms"] = (time.perf_counter() - started) * 1000
        self.latencies_ms.append(result["latency_ms"])
        self.record({"event": "paper_sell" if result["ok"] else "paper_reject", **result})
        return result

    @property
    def success_rate(self) -> float:
        total = self.fills + self.failures
        return self.fills / total if total else 0.0
