# Deployment Guide — BTC/CDI Signal Pipeline

Project `longbiased-beny`
**Audience:** whoever will put the pipeline into operation (production / live trading).
**Goal:** enable a third party to deploy and operate the pipeline **from scratch,
without team support**.

---

## 1. Scope and current state

The product is a **scheduled batch pipeline** (not a web service). It generates the
weekly BTC/CDI allocation signal (CDI is Brazil's interbank rate, the local
risk-free benchmark). Deployment consists of: preparing the environment,
configuring credentials, doing the first dataset/model build, validating, and
**scheduling the daily run**. The generated signal is consumed by an operator
(see [`USER_GUIDE.md`](./USER_GUIDE.md)).

**Current state:** live, trading the author's own capital (paper trade concluded
Aug/2026). Deployment = one machine (workstation
or VM) running the pipeline via the OS scheduler. Production hardening
(containerization, CI/CD, API) is a conditional roadmap — see sec 9.

---

## 2. Execution architecture

```
  [scheduler: cron / Task Scheduler]   (daily, after 00:00 UTC)
                |
                v
  run_daily.py  ──>  1. fetch_raw_data.py        (12+ external APIs, incremental)
                     2. bootstrap_from_original.py (builds dataset_production.csv)
                     3. generate_signal.py         (signal + risk controls)
                |
                v
  data/signal_history.csv  ──>  operator executes the rebalance (manual)
                |
                +─> logs / kill switch alert
```

Each step aborts the pipeline on error (exit code != 0) and has a 600s timeout
(`run_daily.py:48`) so it does not hang on a slow API.

---

## 3. Environment requirements

| Item | Requirement |
|---|---|
| OS | Linux, macOS, or Windows |
| Python | 3.11+ (validated on **3.13**) |
| Hardware | Multi-core CPU (parallel bagged training; validated on Intel Ultra 9). No GPU needed |
| Network | Outbound access to the APIs (Binance, FRED, BigQuery, yfinance, etc.) |
| Credentials | `FRED_API_KEY`; authenticated GCP account for BigQuery (`bq`) |

> **Critical reproducibility:** XGBoost is **not deterministic across CPUs and
> minor versions**. The canonical metrics were validated on Intel Ultra 9 +
> `xgboost==3.2.0`. **When switching machines, always retrain on the target
> machine** (sec 4, step 5) — do not reuse a `cached_models.pkl` trained on other
> hardware. See `MODEL_FINAL.md` sec 9 and `AI_ONBOARDING.md` (reproducibility
> note).

---

## 4. Step-by-step deployment

### Step 1 — Get the code

```bash
git clone <repo-url> longbiased-beny
cd longbiased-beny
```

### Step 2 — Isolated Python environment

**Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
```

**Windows (PowerShell):**
```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
```

The core versions are **pinned** (`pandas==2.3.3`, `numpy==2.4.3`,
`scikit-learn==1.8.0`, `xgboost==3.2.0`) for reproducibility — do not change them.

### Step 3 — Credentials (`.env`)

Create a `.env` file at the repo root with the FRED key (free tier at
https://fred.stlouisfed.org/docs/api/api_key.html):

```
FRED_API_KEY=your_key_here
```

### Step 4 — Authenticate BigQuery (Messari source)

```bash
gcloud auth login          # interactive login
gcloud auth application-default login
bq ls                      # validates that the CLI responds
```

### Step 5 — First full build + training

```bash
python scripts/production/run_daily.py --full --retrain
```

This rebuilds the dataset from scratch and **trains the model on the target
machine** (a mandatory reproducibility step). Produces
`data/dataset_production.csv` and `data/cached_models.pkl`.

### Step 6 — Validate the deployment

```bash
# Test suite (133 tests; includes a look-ahead property test)
pytest -q

# Walk-forward OOS re-validation (~30min; confirms H1 vs H2 metrics)
python scripts/production/walkforward_backtest.py --compare
```

Deployment is OK when the tests pass and the walk-forward reproduces the
`MODEL_FINAL.md` metrics (daily Sortino ~3.8-4.0, DD ~-5.5% (M1; BRL 3.84 / hybrid 3.96),
within seed noise).

### Step 7 — Schedule the daily run

Run **daily after 00:00 UTC**.

**Linux (cron) — example at 00:15 UTC:**
```cron
15 0 * * * cd /path/longbiased-beny && /path/.venv/bin/python scripts/production/run_daily.py >> outputs/results/logs/daily.log 2>&1
```

**Windows (Task Scheduler):** create a daily task that runs
`.venv\Scripts\python.exe scripts\production\run_daily.py` in the repo directory,
redirecting the output to a log.

---

## 5. Production monitoring

| What to monitor | Where | Action |
|---|---|---|
| Generated signal (coverage) | `data/signal_history.csv` | Ensure 1 row per Friday/emergency |
| Kill switch | "RISK MANAGEMENT" block in the output / log | DD <= -12%: investigate regime |
| Rolling accuracy (informational — automatic derisk disabled 2026-06-09) | same output; `Rolling acc 12w` | < 48%: check PSI/drift |
| PSI (feature drift) | `generate_signal.py` output | PSI > 3.0 on 3+ features: investigate sources |
| Step failure | log (`FAILED`/`TIMEOUT` from `run_daily.py`) | Re-run; see Troubleshooting |

**Recommended alert:** trigger an email/notification when the log contains
"RISK MANAGEMENT CONTROLS ACTIVATED" or "Pipeline aborted". (Today the pipeline
only logs; the alert is configured in the scheduler/wrapper — see the roadmap in
sec 9.)

---

## 6. Semi-annual retrain

The retrain is **semi-annual (January and July)**. To run the window:

```bash
python scripts/production/run_daily.py --retrain
```

After the retrain, **re-validate** with the walk-forward (step 6) and check the
PSI of the top features. Do not retrain off-schedule without a reason — it breaks
comparability with the backtest.

---

## 7. Rollback, rebuild and troubleshooting

```bash
# Full rebuild (corrupted dataset)
rm scripts/production/data/dataset_production.csv
python scripts/production/run_daily.py --full --retrain

# Rollback to a previous version (via git)
git log --oneline -- scripts/production/config.py
git checkout <commit> -- scripts/production/config.py \
    scripts/production/build_features.py scripts/production/fetch_raw_data.py
python scripts/production/run_daily.py --full --retrain
```

| Problem | Solution |
|---|---|
| Empty FRED | Check `FRED_API_KEY` in `.env` |
| BigQuery fails | `gcloud auth login` + `bq ls` |
| bitcoin-data.com 429 | Rate limit: wait 30s and re-run |
| `TIMEOUT` in a step | External API slow/down: re-run |
| Model stale | `run_daily.py --retrain` |

Full table: [`scripts/production/INSTRUCTIONS.md`](../scripts/production/INSTRUCTIONS.md) (Troubleshooting).

---

## 8. Deployment checklist

- [ ] Repo cloned, venv created, `pip install -r requirements.txt` OK
- [ ] `.env` with `FRED_API_KEY`
- [ ] BigQuery authenticated (`bq ls` responds)
- [ ] `run_daily.py --full --retrain` completed (dataset + model on the target machine)
- [ ] `pytest -q` green
- [ ] `walkforward_backtest.py --compare` reproduces the `MODEL_FINAL.md` metrics
- [ ] Scheduler (cron / Task Scheduler) configured for after 00:00 UTC
- [ ] Log + kill switch alert configured

---

## 9. Hardening roadmap (conditional, post capital gate)

Items **not yet implemented** — they come in if the capital decision (Q3/2026) is
positive (see deliverables #6 deploy and #7 API):

- Containerization (`Dockerfile`) and/or Infrastructure as code
- CI/CD running `pytest` on every PR
- API (e.g. a REST endpoint with OpenAPI) to distribute the signal to internal systems
- Native automated alerting (today it depends on the scheduler wrapper)

---

*Day-to-day operation: [`USER_GUIDE.md`](./USER_GUIDE.md). Code evolution:
[`DEVELOPMENT_GUIDE.md`](./DEVELOPMENT_GUIDE.md).*
