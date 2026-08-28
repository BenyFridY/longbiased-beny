# Architecture, UX and Acceptance Criteria

**Part of graded deliverable #1 (Product Development Artifacts, 35%).**
Covers the **architecture**, **UX** and **acceptance criteria** components required by
the rubric, and **documents** (without building) the approach to **deployment (#6)**
and **integration (#7)** — project decision: in this single-operator phase (now
live with the author's own capital), those two deliverables are **documented,
not implemented**.

> Model spec:
> [`MODEL_FINAL.md`](./MODEL_FINAL.md). Operations: [`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md).

---

## 1. Architecture

### 1.1 Overview

The product is a **batch pipeline** that turns market data into an allocation
signal. Components (all in `scripts/production/`, orchestrated by
`run_daily.py`):

```
  External sources (12+)                 ┌─────────────────────────────┐
  Binance, BQ/Messari, FRED,             │  run_daily.py (orchestrator) │
  yfinance, on-chain, DefiLlama   ──────>│  3 steps, abort+timeout 600s │
                                          └──────────────┬──────────────┘
                                                         v
  (1) fetch_raw_data.py  ──>  raw_data.csv
                                                         v
  (2) bootstrap_from_original.py  ──>  dataset_production.csv
        frozen enhanced historical base + build_features (new days)
        + backfill of the 3 V36 features
                                                         v
  (3) generate_signal.py
        ├─ training.py        : XGBoost ensemble (160 reg + 160 cls)
        ├─ sizing             : clip(pred x K[regime] x sigmoid(conf), 0, 1)
        ├─ risk_management.py : kill switch + PSI (acc de-risk OFF 2026-06-09)
        └─ output             : formatted signal (CLI) + signal_history.csv
                                                         v
                                 operator executes the rebalance (manual)
```

### 1.2 Layers and technologies

| Layer | Responsibility | Implementation |
|---|---|---|
| Ingestion | Fetch data from 12+ sources (incremental) | `fetch_raw_data.py` (requests, BigQuery, yfinance, fredapi) |
| Dataset | Build the hybrid base (2 layers) + V36 backfill | `bootstrap_from_original.py` |
| Features | Compute the 32 features (macro/on-chain/regime) | `build_features.py`, `src/features/` |
| Model | Train/infer the ensemble | `training.py`, `generate_signal.py` (XGBoost 3.2.0) |
| Sizing | Convert the prediction into a 0-100% allocation | `generate_signal.py` (SMA50/200 regime + sigmoid) |
| Risk controls | Protect the downside and detect drift | `risk_management.py` (kill switch, PSI; acc de-risk disabled 2026-06-09, informational) |
| Output/logging | Display the signal + record history | CLI + `data/signal_history.csv` |
| Quality | Ensure integrity | `tests/` (133 tests), pinned deps |

### 1.3 Key architectural decisions

- **2-layer hybrid dataset:** validated historical base **frozen** (ground
  truth) + new days recomputed — guarantees stability and comparability.
- **Cache fingerprint (sha1)** over features/bags/horizon/params: detects a stale
  model and forces an automatic retrain, avoiding serving an incompatible model.
- **Parallelism** (`ThreadPoolExecutor`, 16 workers) to train the 320 models.
- **Backward-looking guaranteed** by property test (`tests/test_lookahead.py`).
- **Reproducibility** via pinned deps + retrain on the target machine (XGBoost is
  not deterministic across CPUs).

---

## 2. Deployment (#6) and Integration (#7) — documented

> **Project decision:** in the current single-operator phase, deployment and integration are
> **documented, not built**. There is no containerization, CI/CD or API — by
> deliberate choice (infra cost is only justified after the capital gate).

### 2.1 Deployment (#6)

Scheduled batch pipeline (cron / Task Scheduler) running `run_daily.py` daily
after 00:00 UTC. Full step-by-step, monitoring and checklist in
[`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md). Hardening (Docker, CI/CD, high
availability) listed as a **conditional roadmap** (sec 9 of that guide).

### 2.2 Integration (#7) — data contract

Integration with downstream systems happens through the **`signal_history.csv`
data contract** (not a REST API, by phase decision). Current schema:

| Column | Type | Meaning |
|---|---|---|
| `date` | date | Signal date |
| `day` | text | Day of the week (e.g. Fri) |
| `price_usd` | float | BTC price (USD) |
| `regime` | text | BULL / MILD / BEAR |
| `previsao` | float | Predicted BTC return over 3 days |
| `p_up` | float | Probability of an up move (classifier) |
| `confidence_factor` | float | Confidence factor (sigmoid) |
| `allocation` | float | **Target BTC allocation (0-1)** |
| `K_base` | int | Regime K |
| `K_effective` | float | Effective K (base x confidence) |
| `is_emergency` | bool | Emergency rebalance? |
| `retorno_btc` | float | Realized BTC return |
| `retorno_strat` | float | Realized strategy return |
| `action` | text | REBALANCE / HOLD + model tag |

Programmatic consumption: read the CSV (e.g. `pandas.read_csv`) and use the
`allocation` column of the last row. The **`sinal-semanal`** skill automates the
weekly generation and logging. **Roadmap (#7), not implemented:** REST endpoint
with OpenAPI to serve the signal to internal systems.

---

## 3. UX — user experience

### 3.1 Nature of the interface (no GUI)

The product **has no graphical interface** — it is an **operational tool** for the
quant desk. The "UX" is the experience of **command line + structured text
output + CSV file**. This fits the audience (technical operator) and the
stage (internal, single operator); a dashboard is a roadmap item, not a requirement.

### 3.2 Persona and journey

- **Persona:** quant desk operator/manager (technical, reads terminal and CSV).
- **Weekly journey:**
  1. Friday (or emergency): runs `run_daily.py` or triggers the `sinal-semanal` skill.
  2. Reads the formatted signal — focuses on the `>> Allocation` line.
  3. Executes the rebalance (buy/sell) **manually**.
  4. The signal is automatically recorded in `signal_history.csv`.

### 3.3 UX principles applied to the output

- **Scannability:** blocks with headers, labeled fields, separators.
- **Explicit action:** `>> Action` (REBALANCE/HOLD) and `>> Allocation` highlighted.
- **Risk alerts** in their own block (`!!! RISK MANAGEMENT CONTROLS ACTIVATED`)
  when a control fires, with original vs adjusted value.
- **Context:** last rebalance, next retrain, current DD, 12w accuracy.
- **Friction reduction:** the skill catches up missed Fridays if the data
  was delayed.
- **Error handling:** clear failure/timeout messages and a troubleshooting
  table ([`USER_GUIDE.md`](./USER_GUIDE.md) sec 7).

Details on interpreting each field: [`USER_GUIDE.md`](./USER_GUIDE.md) sec 2.2.

---

## 4. Acceptance criteria

### 4.1 Functional

| ID | Criterion | Verification |
|---|---|---|
| AC-1 | `run_daily.py` runs end-to-end without error and generates the day's signal | Manual run / log |
| AC-2 | Rebalance signaled on Fridays and in emergencies (\|ret\| > 8%); HOLD on the other days | Output inspection / `signal_history.csv` |
| AC-3 | Risk controls applied automatically (kill switch; PSI and acc informational — acc de-risk disabled 2026-06-09) | `tests/test_risk_management.py` + output |
| AC-4 | Rebalance signal recorded in `signal_history.csv` with the sec 2.2 schema | CSV inspection |

### 4.2 Quality / engineering

| ID | Criterion | Verification |
|---|---|---|
| AC-5 | Test suite green (133 tests) | `pytest -q` |
| AC-6 | Zero look-ahead/leakage | `tests/test_lookahead.py` (property test) |
| AC-7 | Reproducibility: retraining on the target machine reproduces metrics within seed noise (Sortino std ~0.06) | `walkforward_backtest.py --compare` |

### 4.3 Performance (model acceptance)

| ID | Criterion | Verification |
|---|---|---|
| AC-8 | In backtest/paper trade, beats the baselines: Sortino > static 30/70 and DD << 100% BTC | `MODEL_FINAL.md` sec 2 |
| AC-9 | SMART targets (K1-K10) evaluated at the Q3/2026 gate; conservative floor for the capital go/no-go | project goals plan |

---

*Detailed dataset architecture: [`scripts/production/INSTRUCTIONS.md`](../scripts/production/INSTRUCTIONS.md).
Deployment: [`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md). Usage: [`USER_GUIDE.md`](./USER_GUIDE.md).*
