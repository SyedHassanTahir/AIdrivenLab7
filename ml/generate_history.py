"""Generate synthetic build history (5 features) and flaky test re-run data."""

import numpy as np
import pandas as pd


def main():
    """Generate build_history.csv and test_runs.csv with reproducible randomness."""
    rng = np.random.default_rng(42)
    n = 600

    files_changed = rng.integers(1, 40, n)
    lines_changed = rng.integers(5, 1500, n)
    deps_updated = rng.integers(0, 8, n)
    test_duration_trend = np.round(rng.uniform(-0.20, 0.80, n), 4)
    author_recent_commits = rng.integers(0, 40, n)

    df = pd.DataFrame({
        "files_changed": files_changed,
        "lines_changed": lines_changed,
        "deps_updated": deps_updated,
        "test_duration_trend": test_duration_trend,
        "author_recent_commits": author_recent_commits,
    })

    # Logistic failure score combining change size, dependencies, test trend, and author activity
    noise = rng.normal(0.0, 0.30, n)
    score = (
        0.04 * df["files_changed"]
        + 0.0015 * df["lines_changed"]
        + 0.25 * df["deps_updated"]
        + 2.8 * df["test_duration_trend"]
        - 0.045 * df["author_recent_commits"]
        - 3.1
        + noise
    )
    probability = 1.0 / (1.0 + np.exp(-score))
    df["failed"] = (rng.random(n) < probability).astype(int)

    df.to_csv("ml/build_history.csv", index=False)

    # 5 tests x 20 runs; 2 stable tests and 3 flaky tests
    test_failure_rates = {
        "test_parse_orders": 0.0,
        "test_order_total": 0.0,
        "test_checkout_timeout": 0.35,
        "test_cache_sync": 0.40,
        "test_async_webhook": 0.30,
    }
    rows = []
    for test_name, fail_prob in test_failure_rates.items():
        for run_idx in range(1, 21):
            failed = rng.random() < fail_prob
            rows.append({
                "test": test_name,
                "run": run_idx,
                "result": "fail" if failed else "pass",
            })

    pd.DataFrame(rows).to_csv("ml/test_runs.csv", index=False)
    print(f"Generated {len(df)} build records (failure rate: {df['failed'].mean():.2%})")
    print(f"Generated {len(rows)} test run records across {len(test_failure_rates)} tests")


if __name__ == "__main__":
    main()
