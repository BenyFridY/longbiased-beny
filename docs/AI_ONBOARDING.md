# AI Onboarding — Long-Biased BTC Strategy

**Index for navigating the project quickly.**
Last updated: 2026-06-09

---

## What this project is in 3 lines

Dynamic BTC/CDI allocation system using an XGBoost ensemble (160+160 bags).
The model predicts the BTC return 3 days ahead; allocation is derived from prediction +
regime detection (SMA50/200) + confidence scaling. Weekly rebalance (Friday) +
emergency when \|daily_ret\| > 8%. Universe: BTC spot (long only),
CDI (Brazil's interbank rate, the local risk-free benchmark) as risk-free. **FINAL MODEL CLOSED 2026-04-29.
Current config: M1/M2 (2026-06-09) — LIVE with the author's own capital (as of Aug/2026).**

---

## Reading order

1. **[`MODEL_FINAL.md`](./MODEL_FINAL.md)** — spec of the production model ⭐
2. **[`OVERFIT_TESTS_2026-04-22.md`](./OVERFIT_TESTS_2026-04-22.md)** — overfit audit (7 tests)
3. This doc (`AI_ONBOARDING.md`) — index and quickstart

Everything old (V02-V38 pipelines, pre-H1 audits, papers) is in `archive/`.

---

## Current config (M1, 2026-06-09)

```python
# scripts/production/config.py
K_REGIME = {'BULL': 60, 'MILD': 30, 'BEAR': 15}  # H1 — robust in frozen train
ALLOC_MIN = 0.0      # no-short
ALLOC_MAX = 1.0
SIGMOID_SCALE = 5    # 2026-06-09: 15 → 5 (M1)
HORIZON = 3
BAGS = 160               # 2026-04-29: 80 → 160 (stability)
REBAL_DOW = [4]      # Friday
EMERGENCY_THRESHOLD = 0.08
RETRAIN = 'semi'     # Jan + Jul
```

**32 features** (V29 base 29 + V36 on-chain 3: reserveRisk, funding_rate_ma7, puellMultiple).

**Active risk controls** (`scripts/production/risk_management.py`):
- Kill switch: DD <= -12% -> cap alloc at 15%
- Acc/conf: informational monitoring (x0.5 derisk DISABLED 2026-06-09 — it cost +2.2pp CAGR without reducing DD)
- PSI monitor: informational only

---

## OFFICIAL metrics (BRL, M1, 10-seed, gross, canonical window 2022-01-07 → 2026-04-17)

- CAGR: **+50.5% ± 0.4%** (10-seed std)
- Sortino daily: **3.84 ± 0.05**
- Sharpe excess (daily): **2.35 ± 0.01**
- Max DD daily: **-5.34% ± 0.30%**

**2026 YTD live OOS (105 days)**: strategy **+19.67%** vs BTC **-14.36%**

Live expectation (post-deflation): CAGR 20-35% (BRL), Sortino 1.5-2.5, DD -15 to -25%.

---

## Repo structure

```
longbiased-beny/
|- scripts/production/           # ACTIVE CODE
|  |- run_daily.py               # Daily entry point
|  |- generate_signal.py         # V23 pipeline + risk controls
|  |- risk_management.py         # kill switch + PSI (acc-derisk OFF 2026-06-09)
|  |- config.py                  # K=H1, 32 features
|  |- fetch_raw_data.py
|  |- bootstrap_from_original.py
|  |- build_features.py
|  |- training.py
|  |- walkforward_backtest.py
|  |- INSTRUCTIONS.md
|  |- data/
|  |  |- dataset_production.csv
|  |  |- raw_data.csv
|  |  |- cached_models.pkl
|  |  |- signal_history.csv
|  |- archive/
|     |- experiments/            # Test scripts (overfit_*, final_audit, deflated_sharpe, etc)
|
|- docs/                         # 10 active docs
|  |- MODEL_FINAL.md             # Model spec ⭐
|  |- OVERFIT_TESTS_2026-04-22.md # 7 tests
|  |- AI_ONBOARDING.md           # This file
|  |- USER_GUIDE.md              # Guides (usage, deployment, development)
|  |- DEPLOYMENT_GUIDE.md
|  |- DEVELOPMENT_GUIDE.md
|  |- ARCHITECTURE_UX.md
|  |- EXPLAINABILITY.md
|  |- DESIGN_DECISIONS.md
|  |- RESEARCH_SHORT_FLOOR.md
|  |- archive/                   # History
|     |- pipelines/              # V02-V38 progression
|     |- legacy/                 # Old audits, STATUS, V23, SESSION
|     |- papers/                 # Papers, PROJECT_DESCRIPTION
|
|- outputs/results/
|  |- overfit_tests/             # 6 CSVs with the test results
|  |- walkforward_backtest.csv
|  |- horizon_ablation_4y.csv    # 248 rebals 2022-2026
|  |- retrain_parallel_*.csv     # Retrain frequency experiments
|  |- logs/
|
|- archive/                      # Old history (V02-V22 pipelines)
```

---

## How to run

```bash
# View the day's signal (with risk controls)
python scripts/production/run_daily.py

# View the signal without refetch (debug mode)
python scripts/production/generate_signal.py

# Force retrain (only on 01-Jan or 01-Jul, aligned with the schedule)
python scripts/production/run_daily.py --retrain

# Walk-forward backtest OOS (compare H1 vs H2)
python scripts/production/walkforward_backtest.py --compare

# Full audit with daily DD (uses existing preds, fast)
python scripts/production/archive/experiments/final_audit_daily_dd.py

# Deflated Sharpe (Bailey-Prado)
python scripts/production/archive/experiments/deflated_sharpe.py
```

---

## Recent changes

### Session 2026-04-22/23 (audit + H1 deploy)
1. K: H2 (100/50/20) -> H1 (60/30/15)
2. Risk controls integrated (kill switch, acc derisk, PSI)
3. 7 overfit tests, edge validated (0/100 shuffles, p<0.01)

### Session 2026-04-28/29 (final validation)
1. **Number reconciliation**: discovered the old numbers were single-seed
   on an old machine (CPU-dependent). 10-seed on Ultra 9 + pinned XGBoost 3.2.0
   is the canonical now. Old numbers NOT reproducible (CPU non-determinism).
2. **Confidence-weighted acc derisk**: additional gate - only derisk if the model
   was confident and wrong (acc<48% AND avg conf>80%). Halves false positives.
3. **BAGS 80 -> 160**: 10-seed validation showed lower variance (Sortino std
   0.10 -> 0.06), mean ~equal. Model MUCH more predictable in live.
4. **Cost: 4 bps** (was an 8 bps assumption, adjusted to institutional BRL reality)
5. **10 alternatives tested, 2 accepted**:
   ✅ conf-weighted derisk, ✅ bags=160
   ❌ Huber loss, drop V36, vol overlay, graduated ramp, quantile regression,
      K_BULL=75, rolling vs expanding, regime-triggered retrain, emergency thresh
6. Model confirmed at a local optimum in the backtest landscape.

See [`MODEL_FINAL.md`](./MODEL_FINAL.md) for details.

---

## What NOT to do

1. Do not retrain outside of `run_daily.py --retrain` (it breaks the walk-forward).
2. Do not change `FEATURES_37` without a retrain — the models become incompatible.
3. Do not set `ALLOC_MIN` to negative — that leaves the no-short mandate.
4. Do not remove the risk controls — they were added after the audit for specific reasons.
5. Check `archive/pipelines/` if you want the V02-V38 experiment history.

---

## Quick troubleshooting

| Symptom | Likely cause | Fix |
|---|---|---|
| Signal not updating | stale dataset | `python run_daily.py --full` |
| Features missing | bootstrap did not run | `rm dataset_production.csv && run_daily.py --full` |
| Sortino dropped | stale dataset/feature | Check the latest date + PSI |
| Alloc always 0 | negative pred (normal) | Model is in defensive mode — OK |
| Kill switch active | DD <= -12% | Investigate regime shift, wait for recovery |

---

## Contact

- Repo: `longbiased`
- Deploy: M1 (H1 + sigmoid 5 + 160 bags + risk controls), since 2026-06-09
- Next rebal: Fridays (weekly) + emergency (>8%)
- Next retrain: 2027-01-01 (semi-annual)
- Status: LIVE — trading the author's own capital (paper trade phase concluded Aug/2026)

## CRITICAL reproducibility note

XGBoost training is NOT deterministic across different CPUs. The current cache
(scripts/production/data/cached_models.pkl) was trained on an **Intel Ultra 9
on 2026-04-29 with XGBoost 3.2.0**. If you switch machines or XGBoost version,
the models will produce different predictions even with the same seed.

Solution: pin XGBoost (`requirements.txt: xgboost==3.2.0`) and retrain on the
target machine before live trading.
