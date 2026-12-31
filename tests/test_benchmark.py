from larp_sniper.benchmark import run_benchmarks


def test_benchmark_returns_measurable_percentiles():
    result = run_benchmarks(iterations=100)
    assert result["iterations"] == 100
    assert result["mean_us"] >= 0
    assert result["p95_us"] >= 0
    assert result["p99_us"] >= result["p95_us"]
