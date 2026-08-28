# Development Guide — Maintenance and Evolution

Project `longbiased-beny`
**Audience:** developer who will maintain or evolve the model/code.
**Goal:** set up the development environment and change the code safely,
**without support from the original team**.

---

## 1. Development environment

```bash
git clone <repo-url> longbiased-beny
cd longbiased-beny
python -m venv .venv
# Linux/macOS: source .venv/bin/activate
# Windows:     .\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

Python 3.11+ (validated on 3.13). `requirements.txt` already includes the quality
tools: `pytest`, `pytest-cov`, `black`, `flake8`, `mypy`.

**Pinned versions (do NOT change without revalidating):** `pandas==2.3.3`, `numpy==2.4.3`,
`scipy==1.17.1`, `scikit-learn==1.8.0`, `xgboost==3.2.0`. They are the basis of the
canonical metrics; changing a version changes the backtest numbers.

---

## 2. Canonical source and golden rule

- **`docs/MODEL_FINAL.md` is the single source of truth** for the config and the metrics.
- **Golden rule:** *every* change that affects prediction (features, parameters,
  loss, horizon, training) requires **retrain + 10-seed walk-forward re-validation**
  before becoming canonical. Non-revalidated numbers do not go into `MODEL_FINAL.md`.

---

## 3. Repository structure

```
longbiased-beny/
|- scripts/production/        # ACTIVE CODE (production pipeline)
|  |- run_daily.py            # Entry point: orchestrates the 3 steps
|  |- config.py               # Parameters (K, sigmoid, horizon, bags) + 32 features
|  |- fetch_raw_data.py       # Ingestion from 12+ sources
|  |- bootstrap_from_original.py  # Builds the hybrid dataset
|  |- build_features.py       # Computes the 32 features
|  |- generate_signal.py      # Trains/infers + applies risk controls
|  |- training.py             # XGBoost training helpers
|  |- risk_management.py       # Kill switch + PSI (acc de-risk disabled 2026-06-09, informational only)
|  |- walkforward_backtest.py # Walk-forward OOS validator
|  |- data/                   # dataset, raw, cached_models.pkl, signal_history.csv
|  |- archive/experiments/    # Overfit/audit scripts
|- src/features/              # Reusable feature engineering (macro, regime)
|- tests/                     # Test suite (133 tests)
|- docs/                      # MODEL_FINAL, OVERFIT_TESTS, AI_ONBOARDING, guides, plan
|- outputs/                   # Datasets, results, charts
|- archive/                   # History V02-V22
|- requirements.txt
```

---

## 4. Running the tests

```bash
pytest -q                       # full suite (133 tests)
pytest tests/test_lookahead.py  # property test: features strictly backward-looking
pytest --cov=scripts --cov=src  # with coverage
```

The suite covers: absence of look-ahead/leakage (`test_lookahead.py`), determinism
(`test_determinism.py`), train/serving parity (`test_train_serve.py`), risk
controls (`test_risk_management.py`), config consistency (`test_config_consistency.py`),
signal logic (`test_signal_logic.py`) and CDI (Brazil's interbank rate / local
risk-free benchmark) rates (`test_cdi_rates.py`).
**Run the suite before and after any change.**

---

## 5. How to make common changes

| I want to... | Where to change | Mandatory steps afterwards |
|---|---|---|
| Change K / sigmoid / horizon / bags | `scripts/production/config.py` | `run_daily.py --retrain` + walk-forward + `pytest` |
| Add/remove a feature | `config.py` (`FEATURES_37`) + `build_features.py` | retrain (models become incompatible) + revalidate |
| Add a data source | `fetch_raw_data.py` (new `fetch_*`) + `build_features.py` | check train/serve alignment + revalidate |
| Adjust a risk control | `risk_management.py` | `pytest tests/test_risk_management.py` + impact backtest |
| Change sizing logic | `generate_signal.py` / `walkforward_backtest.py` | keep the two in parity + revalidate |

> **Watch train/serve parity:** features are computed at training time and at
> serving time through different code paths; changes must keep the two identical
> (there is a history of skew bugs, e.g. log vs simple CUSUM — `MODEL_FINAL.md` sec 9).

---

## 6. Mandatory re-validation

```bash
# Walk-forward OOS, compares H1 vs H2 (~30min)
python scripts/production/walkforward_backtest.py --compare

# Daily DD audit (fast, uses existing preds)
python scripts/production/archive/experiments/final_audit_daily_dd.py

# Deflated Sharpe (Bailey-Prado)
python scripts/production/archive/experiments/deflated_sharpe.py
```

A change is only accepted if the metrics stay within seed noise
(daily Sortino std ~0.06) or improve robustly (test on 10 seeds,
not 1).

---

## 7. What NOT to do

1. Do not retrain outside `run_daily.py --retrain` (it breaks walk-forward comparability).
2. Do not change `FEATURES_37` without retraining — cached models become incompatible.
3. Do not set `ALLOC_MIN` negative — it violates the no-short mandate.
4. Do not remove risk controls — they were added after audits for specific reasons.
5. Do not reuse `cached_models.pkl` on another machine — retrain on the target hardware.

---

## 8. Reproducibility

XGBoost **is not deterministic across CPUs and minor versions**. Therefore:
- Core deps pinned in `requirements.txt`.
- The model cache carries a *fingerprint* (sha1 over features/bags/horizon/params)
  to detect a stale config and force an automatic retrain.
- When validating/operating on a new machine: **retrain on the target machine**
  before trusting the numbers. Canonical metrics = Intel Ultra 9 + `xgboost==3.2.0`.

---

## 9. Contribution workflow

- One branch per feature; PR to `main` (history: PRs #1 audit, #2 experiments,
  #3 weekly-signal-tooling).
- Before the PR: `pytest -q` green + (if prediction is affected) revalidated
  walk-forward.
- Document the change in the `MODEL_FINAL.md` history (sec 9) when changing
  canonical config/metrics.
- Formatting/lint: `black .` and `flake8` before committing.

---

*Model spec: [`MODEL_FINAL.md`](./MODEL_FINAL.md). Operations:
[`USER_GUIDE.md`](./USER_GUIDE.md). Deployment:
[`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md).*
