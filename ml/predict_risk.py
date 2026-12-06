"""Predict build failure risk from Git diff and Git commit history."""

import os
import subprocess
import sys

import joblib
import pandas as pd

FEATURES = [
    "files_changed",
    "lines_changed",
    "deps_updated",
    "test_duration_trend",
    "author_recent_commits",
]


def run_git(args):
    """Run a git command and return stdout, or empty string on failure."""
    res = subprocess.run(
        ["git"] + args,
        capture_output=True,
        text=True,
    )
    if res.returncode != 0:
        return ""
    return res.stdout


def count_author_recent_commits():
    """Count commits by the HEAD commit author in the last 14 days."""
    author_email = run_git(["log", "-1", "--format=%ae", "HEAD"]).strip()
    if not author_email:
        return 0
    count_out = run_git([
        "rev-list",
        "--count",
        "--since=14 days ago",
        f"--author={author_email}",
        "HEAD",
    ]).strip()
    return int(count_out) if count_out.isdigit() else 0


def estimate_test_duration_trend(base, files_changed, lines_changed):
    """Estimate test duration trend from Git change growth and recent commit history."""
    # Measure recent commit churn vs earlier commits, combined with current diff size
    log_out = run_git(["log", "-n", "10", "--shortstat", "--format="])
    commit_lines = []
    for line in log_out.splitlines():
        line = line.strip()
        if not line:
            continue
        total = 0
        for token in line.split(","):
            parts = token.strip().split()
            if len(parts) >= 2 and ("insertion" in parts[1] or "deletion" in parts[1]):
                if parts[0].isdigit():
                    total += int(parts[0])
        commit_lines.append(total)

    if len(commit_lines) >= 4:
        recent_avg = sum(commit_lines[:2]) / 2.0
        older_avg = max(sum(commit_lines[2:]) / len(commit_lines[2:]), 1.0)
        hist_trend = (recent_avg - older_avg) / older_avg
    else:
        hist_trend = 0.0

    # Combine historical churn growth with current diff scale, bounded to [-0.20, 0.80]
    diff_pressure = (lines_changed / 1500.0) * 0.5 + (files_changed / 40.0) * 0.3
    trend = 0.25 * max(-0.5, min(hist_trend, 1.5)) + 0.75 * diff_pressure
    return round(max(-0.20, min(trend, 0.80)), 4)


def diff_features(base):
    """Extract all 5 change and history features against base ref."""
    result = subprocess.run(
        ["git", "diff", "--numstat", f"{base}...HEAD"],
        capture_output=True,
        text=True,
        check=True,
    ).stdout

    files_changed = 0
    lines_changed = 0
    deps_updated = 0

    for line in result.strip().splitlines():
        if not line.strip():
            continue
        parts = line.split("\t")
        if len(parts) < 3:
            continue
        added_str, deleted_str, path = parts[0], parts[1], parts[2]
        files_changed += 1

        # Binary files show '-' in numstat output
        added = 0 if added_str == "-" else int(added_str)
        deleted = 0 if deleted_str == "-" else int(deleted_str)
        lines_changed += added + deleted

        if os.path.basename(path) == "requirements.txt":
            deps_updated += added

    author_recent_commits = count_author_recent_commits()
    test_duration_trend = estimate_test_duration_trend(base, files_changed, lines_changed)

    return {
        "files_changed": files_changed,
        "lines_changed": lines_changed,
        "deps_updated": deps_updated,
        "test_duration_trend": test_duration_trend,
        "author_recent_commits": author_recent_commits,
    }


def classify_risk(probability):
    """Classify probability into LOW, MEDIUM, or HIGH risk."""
    if probability < 0.30:
        return "LOW"
    if probability < 0.60:
        return "MEDIUM"
    return "HIGH"


def top_reasons(model, feats_df):
    """Return the top 2 contributing feature reasons for the prediction."""
    values = feats_df.iloc[0]
    if hasattr(model, "coef_"):
        scores = model.coef_[0] * values.values
    elif hasattr(model, "feature_importances_"):
        # Weight feature importances by normalized feature magnitude
        scales = pd.Series([40.0, 1500.0, 8.0, 0.8, 40.0], index=FEATURES)
        normalized = (values.abs() / scales).values
        scores = model.feature_importances_ * normalized
    else:
        scores = values.values

    ranked = sorted(
        zip(FEATURES, values.values, scores),
        key=lambda item: item[2],
        reverse=True,
    )
    return [(name, val) for name, val, _ in ranked[:2]]


def main():
    """Score current branch changes and emit report files and outputs."""
    base = sys.argv[1] if len(sys.argv) > 1 else "origin/main"
    feats = diff_features(base)
    feats_df = pd.DataFrame([feats], columns=FEATURES)

    model = joblib.load("ml/model.joblib")
    probability = float(model.predict_proba(feats_df)[0][1])
    level = classify_risk(probability)
    reasons = top_reasons(model, feats_df)

    print(f"Build risk: {level} ({probability:.2%})")
    print("Top reasons:")
    for name, val in reasons:
        print(f"  - {name}: {val}")

    reason_lines = "\n".join(f"- **{name}**: `{val}`" for name, val in reasons)
    feature_lines = "\n".join(f"| `{k}` | `{feats[k]}` |" for k in FEATURES)
    comment = (
        f"## AI Build Risk Report\n\n"
        f"- **Risk Level:** `{level}`\n"
        f"- **Failure Probability:** `{probability:.2%}`\n\n"
        f"### Top 2 Risk Drivers\n"
        f"{reason_lines}\n\n"
        f"### Extracted Change Features\n"
        f"| Feature | Value |\n"
        f"| --- | --- |\n"
        f"{feature_lines}\n"
    )

    with open("risk_comment.md", "w", encoding="utf-8") as f:
        f.write(comment)

    with open("risk_level.txt", "w", encoding="utf-8") as f:
        f.write(level + "\n")

    github_output = os.environ.get("GITHUB_OUTPUT")
    if github_output:
        with open(github_output, "a", encoding="utf-8") as f:
            f.write(f"level={level}\n")


if __name__ == "__main__":
    main()
