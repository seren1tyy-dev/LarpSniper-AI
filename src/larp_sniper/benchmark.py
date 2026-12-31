"""Repeatable microbenchmarks for scoring and JSONL parsing."""

import json
import statistics
import time

from .config import Settings
from .models import CandidateStats, TokenLaunch
from .strategy import SniperStrategy


def run_benchmarks(iterations: int = 20_000) -> dict:
    strategy = SniperStrategy(Settings())
    token = TokenLaunch(mint="B" * 32, market_cap_sol=10)
    stats = CandidateStats(
        mint=token.mint,
        buys=12,
        buy_volume_sol=3,
        unique_traders={str(i) for i in range(12)},
        creator_holding_pct=2,
        top10_holding_pct=42,
        v_sol_in_bonding_curve=30,
    )
    samples = []
    for _ in range(iterations):
        start = time.perf_counter_ns()
        strategy.score(token, stats)
        samples.append((time.perf_counter_ns() - start) / 1_000)
    ordered = sorted(samples)
    return {
        "iterations": iterations,
        "mean_us": statistics.fmean(samples),
        "median_us": statistics.median(samples),
        "p95_us": ordered[min(len(ordered) - 1, int(len(ordered) * 0.95))],
        "p99_us": ordered[min(len(ordered) - 1, int(len(ordered) * 0.99))],
    }


def parse_jsonl_benchmark(path: str, iterations: int = 5) -> dict:
    content = open(path, encoding="utf-8").read()
    count = 0
    elapsed = []
    for _ in range(iterations):
        start = time.perf_counter()
        count = sum(
            1
            for line in content.splitlines()
            if line.strip() and isinstance(json.loads(line), dict)
        )
        elapsed.append(time.perf_counter() - start)
    return {
        "rows": count,
        "iterations": iterations,
        "mean_ms": statistics.fmean(elapsed) * 1000,
        "rows_per_second": count / statistics.fmean(elapsed) if count else 0,
    }
