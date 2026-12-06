"""Measure p95 latency, p99 latency, and peak memory of parse_orders."""

import json
import sys
import time
import tracemalloc

from app.orders import parse_orders

SAMPLE = [f"{i},item{i},{i % 5 + 1},{i * 0.5 + 1}" for i in range(5000)]
RUNS = 200


def measure_performance(runs=RUNS):
    """Benchmark parse_orders and return p95_ms, p99_ms, and peak_memory_kb."""
    # Warm-up calls to stabilize CPU frequency and caches before measurement
    for _ in range(3):
        parse_orders(SAMPLE)

    # Measure latency over 200 runs without tracemalloc overhead
    times_ms = []
    for _ in range(runs):
        start = time.perf_counter()
        parse_orders(SAMPLE)
        elapsed_ms = (time.perf_counter() - start) * 1000.0
        times_ms.append(elapsed_ms)

    # Measure peak memory on a representative call using tracemalloc
    tracemalloc.start()
    parse_orders(SAMPLE)
    _, peak_bytes = tracemalloc.get_traced_memory()
    tracemalloc.stop()

    times_ms.sort()
    p95_idx = int(0.95 * runs) - 1
    p99_idx = int(0.99 * runs) - 1

    return {
        "p95_ms": round(times_ms[p95_idx], 3),
        "p99_ms": round(times_ms[p99_idx], 3),
        "peak_memory_kb": round(peak_bytes / 1024.0, 2),
    }


def main():
    """Run benchmark and write metrics JSON to the specified output file."""
    output_path = sys.argv[1] if len(sys.argv) > 1 else "perf/current.json"
    metrics = measure_performance()
    with open(output_path, "w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    print(f"Wrote {output_path}: {metrics}")


if __name__ == "__main__":
    main()
