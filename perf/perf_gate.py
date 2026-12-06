"""Compare current performance metrics against baseline thresholds."""

import json
import os
import sys


def get_threshold(env_name, default_pct):
    """Read a percentage threshold from an environment variable."""
    raw = os.environ.get(env_name)
    if raw is None or raw.strip() == "":
        return float(default_pct)
    return float(raw)


def pct_increase(baseline_val, current_val):
    """Calculate percentage increase from baseline to current."""
    if baseline_val <= 0:
        return 0.0
    return ((current_val - baseline_val) / baseline_val) * 100.0


def main():
    """Evaluate p95, p99, and peak memory against configurable thresholds."""
    baseline_path = sys.argv[1] if len(sys.argv) > 1 else "perf/baseline.json"
    current_path = sys.argv[2] if len(sys.argv) > 2 else "perf/current.json"

    with open(baseline_path, "r", encoding="utf-8") as f:
        baseline = json.load(f)
    with open(current_path, "r", encoding="utf-8") as f:
        current = json.load(f)

    checks = [
        ("p95_ms", get_threshold("PERF_P95_THRESHOLD_PCT", 10.0)),
        ("p99_ms", get_threshold("PERF_P99_THRESHOLD_PCT", 20.0)),
        ("peak_memory_kb", get_threshold("PERF_MEM_THRESHOLD_PCT", 15.0)),
    ]

    failures = []
    for metric, max_pct in checks:
        base_val = baseline[metric]
        curr_val = current[metric]
        delta_pct = pct_increase(base_val, curr_val)
        status = "FAIL" if delta_pct > max_pct else "OK"
        print(
            f"{metric}: baseline={base_val}, current={curr_val}, "
            f"change={delta_pct:+.2f}% (limit=+{max_pct:.1f}%) [{status}]"
        )
        if delta_pct > max_pct:
            failures.append(
                f"{metric} regressed by {delta_pct:.2f}% (limit {max_pct:.1f}%)"
            )

    if failures:
        print("Performance gate FAILED:")
        for msg in failures:
            print(f"  - {msg}")
        sys.exit(1)

    print("Performance OK")


if __name__ == "__main__":
    main()
