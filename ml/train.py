"""Train, compare, and select the best build failure prediction model."""

import joblib
import pandas as pd
from sklearn.ensemble import RandomForestClassifier
from sklearn.linear_model import LogisticRegression
from sklearn.metrics import confusion_matrix, f1_score, precision_score, recall_score
from sklearn.model_selection import train_test_split

ORIGINAL_FEATURES = ["files_changed", "lines_changed", "deps_updated"]
FEATURES = [
    "files_changed",
    "lines_changed",
    "deps_updated",
    "test_duration_trend",
    "author_recent_commits",
]


def evaluate_model(model, x_test, y_test):
    """Return precision, recall, false alarm rate, and f1 score."""
    pred = model.predict(x_test)
    precision = precision_score(y_test, pred, zero_division=0)
    recall = recall_score(y_test, pred, zero_division=0)
    f1 = f1_score(y_test, pred, zero_division=0)
    tn, fp, fn, tp = confusion_matrix(y_test, pred).ravel()
    false_alarm_rate = fp / (fp + tn) if (fp + tn) > 0 else 0.0
    return {
        "precision": precision,
        "recall": recall,
        "false_alarm_rate": false_alarm_rate,
        "f1": f1,
    }


def make_models():
    """Return fresh instances of both candidate classifiers."""
    return {
        "LogisticRegression": LogisticRegression(max_iter=5000),
        "RandomForestClassifier": RandomForestClassifier(random_state=42),
    }


def train_feature_set(df, feature_cols, train_idx, test_idx):
    """Train and evaluate both models on the given feature subset."""
    x_train = df.loc[train_idx, feature_cols]
    x_test = df.loc[test_idx, feature_cols]
    y_train = df.loc[train_idx, "failed"]
    y_test = df.loc[test_idx, "failed"]

    results = {}
    fitted = {}
    for name, model in make_models().items():
        model.fit(x_train, y_train)
        results[name] = evaluate_model(model, x_test, y_test)
        fitted[name] = model
    return results, fitted


def write_metrics_report(before_res, after_res, chosen_name, explanation):
    """Write ml/metrics.md comparing before and after model performance."""
    lines = [
        "# Build Failure Model Evaluation (`ml/metrics.md`)",
        "",
        "Comparison of `LogisticRegression` and `RandomForestClassifier` on the same 75/25 "
        "stratified test split (`random_state=42`) before and after adding "
        "`test_duration_trend` and `author_recent_commits`.",
        "",
        "| Model | Feature Set | Precision | Recall | False Alarm Rate |",
        "| --- | --- | ---: | ---: | ---: |",
    ]
    for label, res_map in [("Before (3 features)", before_res), ("After (5 features)", after_res)]:
        for model_name in ["LogisticRegression", "RandomForestClassifier"]:
            m = res_map[model_name]
            lines.append(
                f"| {model_name} | {label} | {m['precision']:.4f} | "
                f"{m['recall']:.4f} | {m['false_alarm_rate']:.4f} |"
            )

    lines.extend([
        "",
        f"**Selected Model:** `{chosen_name}` (saved to `ml/model.joblib`)",
        "",
        explanation,
        "",
    ])

    with open("ml/metrics.md", "w", encoding="utf-8") as f:
        f.write("\n".join(lines))


def main():
    """Train models before/after new features, save best model and ml/metrics.md."""
    df = pd.read_csv("ml/build_history.csv")
    train_idx, test_idx = train_test_split(
        df.index, test_size=0.25, stratify=df["failed"], random_state=42
    )

    before_res, _ = train_feature_set(df, ORIGINAL_FEATURES, train_idx, test_idx)
    after_res, after_models = train_feature_set(df, FEATURES, train_idx, test_idx)

    print("=== Before (3 features) ===")
    for name, m in before_res.items():
        print(
            f"{name}: precision={m['precision']:.4f}, "
            f"recall={m['recall']:.4f}, false_alarm_rate={m['false_alarm_rate']:.4f}"
        )

    print("=== After (5 features) ===")
    for name, m in after_res.items():
        print(
            f"{name}: precision={m['precision']:.4f}, "
            f"recall={m['recall']:.4f}, false_alarm_rate={m['false_alarm_rate']:.4f}"
        )

    # Select model with higher F1 score (tie-break on lower false alarm rate)
    chosen_name = max(
        after_res.keys(),
        key=lambda n: (after_res[n]["f1"], -after_res[n]["false_alarm_rate"]),
    )
    chosen_metrics = after_res[chosen_name]
    other_name = [n for n in after_res if n != chosen_name][0]
    other_metrics = after_res[other_name]

    explanation = (
        f"We selected {chosen_name} because with all five features it achieved a higher "
        f"F1 balance (precision {chosen_metrics['precision']:.4f}, recall "
        f"{chosen_metrics['recall']:.4f}, false alarm rate "
        f"{chosen_metrics['false_alarm_rate']:.4f}) compared to {other_name} "
        f"(precision {other_metrics['precision']:.4f}, recall "
        f"{other_metrics['recall']:.4f}, false alarm rate "
        f"{other_metrics['false_alarm_rate']:.4f})."
    )

    joblib.dump(after_models[chosen_name], "ml/model.joblib")
    write_metrics_report(before_res, after_res, chosen_name, explanation)
    print(f"Saved {chosen_name} model to ml/model.joblib and wrote ml/metrics.md")


if __name__ == "__main__":
    main()
