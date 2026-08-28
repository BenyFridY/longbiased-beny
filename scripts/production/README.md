# `scripts/production/` — Active pipeline

Production code for the E1 D7 + H1 model (no-short, with risk controls). Single
entry point: **`run_daily.py`**.

> **Detailed operations manual:** [`INSTRUCTIONS.md`](./INSTRUCTIONS.md).
> Operator usage: [`../../docs/USER_GUIDE.md`](../../docs/USER_GUIDE.md).
> Deployment: [`../../docs/DEPLOYMENT_GUIDE.md`](../../docs/DEPLOYMENT_GUIDE.md).

## Run

```bash
python scripts/production/run_daily.py            # today's signal
python scripts/production/run_daily.py --retrain  # force retrain (Jan/Jul)
python scripts/production/run_daily.py --full     # full data rebuild
```

## Modules

| File | Purpose |
|---|---|
| `run_daily.py` | Orchestrator: runs the 3 steps (fetch -> bootstrap -> signal) with abort + 600s timeout |
| `config.py` | Parameters (K, sigmoid, horizon, bags) + list of the 32 features |
| `fetch_raw_data.py` | Incremental ingestion from 12+ sources -> `data/raw_data.csv` |
| `bootstrap_from_original.py` | Builds the hybrid dataset (frozen base + new days + V36 backfill) |
| `build_features.py` | Computes the 32 features |
| `training.py` | XGBoost training helpers (parallel bagging) |
| `generate_signal.py` | Trains/infers the ensemble, does the sizing and applies risk controls |
| `risk_management.py` | Kill switch + PSI monitor (acc de-risk disabled 2026-06-09, informational) |
| `walkforward_backtest.py` | Walk-forward OOS validator (H1 vs H2 re-validation) |
| `backfill_signal.py` | Backfill of missed Fridays in the signal history (AUTO mode) |
| `dashboard.py` | Streamlit dashboard (read-only over the CSVs, does not run the model) |

## Data (`data/`)

| File | Contents |
|---|---|
| `raw_data.csv` | Raw data from the sources |
| `dataset_production.csv` | 32 features (hybrid dataset) |
| `cached_models.pkl` | Trained ensemble (160 reg + 160 cls) |
| `signal_history.csv` | Signal history (feeds DD and rolling accuracy) |

`archive/experiments/` holds overfit/audit scripts (deflated Sharpe,
kill-switch sim, etc.).
