"""Detect flaky tests from repeated test run history."""

import pandas as pd


def count_flips(series):
    """Count transitions between pass and fail in consecutive runs."""
    diffs = series.diff().dropna()
    return int((diffs != 0).sum())


def main():
    """Rank tests by flip rate and quarantine tests with rate >= 0.20."""
    df = pd.read_csv("ml/test_runs.csv").sort_values(["test", "run"])
    df["fail"] = (df["result"] == "fail").astype(int)

    summary = df.groupby("test").agg(
        runs=("fail", "count"),
        failures=("fail", "sum"),
        flips=("fail", count_flips),
    )
    summary["flip_rate"] = summary["flips"] / (summary["runs"] - 1)
    summary = summary.sort_values("flip_rate", ascending=False)

    print("Flaky test ranking:")
    for test_name, row in summary.iterrows():
        print(
            f"  {test_name}: flip_rate={row['flip_rate']:.2f} "
            f"(flips={int(row['flips'])}, failures={int(row['failures'])}/{int(row['runs'])})"
        )

    quarantined = summary[summary["flip_rate"] >= 0.20].index.tolist()
    with open("quarantine.txt", "w", encoding="utf-8") as f:
        for test_name in quarantined:
            f.write(f"{test_name}\n")

    print(f"Quarantined {len(quarantined)} test(s) to quarantine.txt")


if __name__ == "__main__":
    main()
