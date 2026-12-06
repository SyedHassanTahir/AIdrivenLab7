# AI-Enabled CI Pipeline (`ai-ci-lab`)

An AI-powered Continuous Integration pipeline built with **Python 3.12**, **scikit-learn**, **pytest**, **flake8**, **GitHub Actions**, and **Jenkins**. The pipeline predicts build failure risk from Git diffs and commit history, quarantines flaky tests, routes test execution based on risk level, and enforces a multi-metric performance gate.

## Project Structure

```text
ai-ci-lab/
├── app/
│   ├── __init__.py
│   ├── orders.py          # Order parsing & total calculation
│   └── inventory.py       # Stock management (add, remove, low-stock detection)
├── tests/
│   ├── test_orders.py     # Order tests (2 marked @pytest.mark.core)
│   └── test_inventory.py  # Inventory tests (3 marked @pytest.mark.core)
├── ml/
│   ├── generate_history.py # Synthetic build history (5 features) & test re-run data
│   ├── train.py            # Trains & compares LogisticRegression vs RandomForestClassifier
│   ├── predict_risk.py     # Extracts Git diff/history features & scores PR risk
│   ├── flaky.py            # Computes flip rates & writes quarantine.txt
│   └── metrics.md          # Before/after model comparison & model selection rationale
├── perf/
│   ├── __init__.py
│   ├── measure.py          # Measures p95, p99 latency & tracemalloc peak memory
│   └── perf_gate.py        # Compares current vs baseline against env-configurable limits
├── .github/workflows/
│   └── ci.yml              # GitHub Actions workflow (risk -> test -> perf + PR comments)
├── Dockerfile.jenkins      # Jenkins LTS + Python 3 + Git image
├── Jenkinsfile             # Declarative Jenkins pipeline with parallel lint/test & PR perf gate
├── pytest.ini              # Registers the `core` marker
├── requirements.txt        # Pinned Python dependencies
└── .gitignore
```

## 1. Local Setup (Python 3.12)

```bash
python -m venv .venv
# Windows PowerShell:
.venv\Scripts\Activate.ps1
# Linux / macOS:
# source .venv/bin/activate

pip install -r requirements.txt
```

## 2. Application Tests & Linting

```bash
flake8 app tests --max-line-length 100
python -m pytest tests -v
python -m pytest tests -m core -v
```

- `pytest -m core -v` runs the fast core subset (`test_parse_orders`, `test_order_total`, `test_add_new_stock`, `test_add_existing_stock`, `test_remove_stock`).
- `pytest tests -v` runs the full suite (9 tests).

## 3. AI Predictive Failure Detection & Flaky Test Quarantine

1. **Generate synthetic build history and test run history:**
   ```bash
   python ml/generate_history.py
   ```
   Generates `ml/build_history.csv` (600 builds with `files_changed`, `lines_changed`, `deps_updated`, `test_duration_trend`, `author_recent_commits`) and `ml/test_runs.csv` (5 tests x 20 runs).

2. **Train and compare models:**
   ```bash
   python ml/train.py
   ```
   Evaluates `LogisticRegression(max_iter=5000)` and `RandomForestClassifier(random_state=42)` on a stratified 75/25 split (`random_state=42`) before and after the two added features, writes the comparison table to [`ml/metrics.md`](ml/metrics.md), and saves the best model to `ml/model.joblib`.

3. **Predict pull request risk:**
   ```bash
   python ml/predict_risk.py origin/main
   ```
   Classifies risk as:
   - `LOW` (`< 0.30`): fast path (`pytest -m core`)
   - `MEDIUM` (`0.30` to `< 0.60`): full test suite
   - `HIGH` (`>= 0.60`): full test suite + extra review

   Writes `risk_comment.md`, `risk_level.txt`, and appends `level=<LEVEL>` to `$GITHUB_OUTPUT` when set.

4. **Detect flaky tests:**
   ```bash
   python ml/flaky.py
   ```
   Ranks tests by consecutive-run flip rate and writes tests with `flip_rate >= 0.20` to `quarantine.txt`.

## 4. Performance Gate

Measure a baseline and a candidate run (200 iterations of `parse_orders` over 5,000 lines, plus `tracemalloc` peak memory):

```bash
python -m perf.measure perf/baseline.json
python -m perf.measure perf/current.json
python perf/perf_gate.py
```

Default regression limits (configurable via environment variables):

| Metric | Environment Variable | Default Limit |
| --- | --- | --- |
| `p95_ms` | `PERF_P95_THRESHOLD_PCT` | `10` (`+10%`) |
| `p99_ms` | `PERF_P99_THRESHOLD_PCT` | `20` (`+20%`) |
| `peak_memory_kb` | `PERF_MEM_THRESHOLD_PCT` | `15` (`+15%`) |

`perf/perf_gate.py` exits with code `1` if any limit is exceeded and prints `Performance OK` otherwise.

## 5. GitHub Actions CI Pipeline

The workflow in [`.github/workflows/ci.yml`](.github/workflows/ci.yml) triggers on `pull_request` to `main` with minimal permissions (`contents: read` globally, plus `pull-requests: write` only on the `risk` job) and runs three chained jobs:

1. **`risk`**: Generates history, trains the model, scores the PR diff against `origin/${{ github.base_ref }}`, writes `$GITHUB_STEP_SUMMARY`, runs `ml/flaky.py`, and posts (or updates in place via `<!-- ai-risk-report -->`) the risk report PR comment.
2. **`test`** (`needs: risk`): Runs `flake8`, then runs `pytest -m core` if `LOW` risk or the full `pytest` suite otherwise.
3. **`perf`** (`needs: test`): Checks out `app/` from the base branch on the same runner to measure `perf/baseline.json`, restores `HEAD -- app` to measure `perf/current.json`, and runs `perf/perf_gate.py`.

### Branch Protection & Graded PR Demonstrations

1. On GitHub, go to **Settings -> Branches -> Add branch protection rule** for `main`, require a pull request approval, and require status checks: `risk`, `test`, `perf`.
2. **LOW-risk PR** (`feature/small-change`): add a 1-line comment to `tests/test_orders.py` and open a PR -> `risk` posts a `LOW` comment; `test` runs only core tests.
3. **HIGH-risk PR** (`feature/big-change`): add bulk test files and 5 packages to `requirements.txt` and open a PR -> `risk` posts a `HIGH` comment; `test` runs the full suite; re-running the workflow updates the existing bot comment instead of creating a duplicate.
4. **Performance Gate PRs** (both targeting `main`):
   - *Failing PR* (`perf/slow-orders`): add `_ = sum(i * i for i in range(200))` inside the `parse_orders` loop -> `perf` job fails with exit code `1`.
   - *Passing / Optimized PR* (`perf/fast-orders`): optimize `parse_orders` (e.g., list comprehension / pre-bound locals) -> `perf` job passes (`Performance OK`).

## 6. Jenkins Pipeline

### Start Jenkins in Docker

```bash
docker build -f Dockerfile.jenkins -t jenkins-python .
docker run -d --name jenkins -p 8080:8080 -v jenkins_home:/var/jenkins_home jenkins-python
docker exec jenkins cat /var/jenkins_home/secrets/initialAdminPassword
```

Open `http://localhost:8080`, unlock Jenkins, install suggested plugins, create a **Multibranch Pipeline** named `ai-ci-lab` pointing to your GitHub repository URL, and run **Scan Multibranch Pipeline Now**.

### Pipeline Behavior (`Jenkinsfile`)

- **Install**: Creates `.venv` and installs `requirements.txt`.
- **Risk Score**: Fetches `origin/main`, trains the model, predicts risk, runs `flaky.py`, and stores `risk_level.txt` in `env.RISK`.
- **Test**: Runs **Lint** (`flake8`) and **Pytest** (`core` for `LOW`, full suite otherwise) in **parallel**.
- **Performance Gate**: Runs only on pull request builds (`when { expression { return env.CHANGE_ID != null } }`).
- **Post actions**:
  - `always`: Archives `risk_comment.md` and `quarantine.txt` on every build.
  - `failure`: Prints both `risk_comment.md` and `quarantine.txt` to the console log.

### Capturing Passing & Failing Jenkins Builds

- **Passing build**: Run the Multibranch Pipeline on a clean feature PR branch (e.g. `feature/small-change`) or `main` -> all stages pass and `risk_comment.md` + `quarantine.txt` appear under **Build Artifacts**.
- **Failing build**: Open a PR branch with either a `flake8`/test error or the `parse_orders` slowdown -> the pipeline fails, the `post { failure }` block prints the risk report and quarantine list in **Console Output**, and `risk_comment.md` + `quarantine.txt` are still archived.
