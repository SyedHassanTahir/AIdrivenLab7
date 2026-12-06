# Build Failure Model Evaluation (`ml/metrics.md`)

Comparison of `LogisticRegression` and `RandomForestClassifier` on the same 75/25 stratified test split (`random_state=42`) before and after adding `test_duration_trend` and `author_recent_commits`.

| Model | Feature Set | Precision | Recall | False Alarm Rate |
| --- | --- | ---: | ---: | ---: |
| LogisticRegression | Before (3 features) | 0.6727 | 0.5606 | 0.2143 |
| RandomForestClassifier | Before (3 features) | 0.6207 | 0.5455 | 0.2619 |
| LogisticRegression | After (5 features) | 0.7377 | 0.6818 | 0.1905 |
| RandomForestClassifier | After (5 features) | 0.6296 | 0.5152 | 0.2381 |

**Selected Model:** `LogisticRegression` (saved to `ml/model.joblib`)

We selected LogisticRegression because with all five features it achieved a higher F1 balance (precision 0.7377, recall 0.6818, false alarm rate 0.1905) compared to RandomForestClassifier (precision 0.6296, recall 0.5152, false alarm rate 0.2381).
