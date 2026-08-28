# Production Pipeline — Operations Manual

## Current Model: E1 D7 + H1 (no-short, with risk controls)

This pipeline generates the daily BTC/CDI allocation signal (CDI: Brazil's
interbank rate, the local risk-free benchmark) using the **E1 D7 (32 features)
+ H1 K-config + risk controls** model, current config **M1/M2 since
2026-06-09** (sigmoid 15 -> 5, acc-derisk disabled, emergency post-close). H1
in production since 2026-04-22 (after the overfit audit that motivated
H2 -> H1).

**Configuration (in `config.py`):**
- 32 features (29 original V29 + 3 V36 on-chain: reserveRisk, funding_rate_ma7, puellMultiple)
- K_REGIME = **{BULL: 60, MILD: 30, BEAR: 15}**  *(H1, previously H2 100/50/20)*
- Floor = 0 (no-short, long-biased mandate)
- Sigmoid confidence scale = **5** (15 -> 5 on 2026-06-09, M1)
- Horizon = 3 days
- Bags = **160 per ensemble** (160 reg + 160 cls = **320 models**) — updated 2026-04-29 (was 80, i.e. 80+80=160)
- Rebalance = Friday (or emergency if |daily_ret| > 8%)
- Retrain = semi-annual (Jan + Jul)

**Risk controls** (in `risk_management.py`, applied automatically in
`generate_signal.py`):

| Control | Rule | Action |
|----------|-------|------|
| Kill switch | Cumulative DD <= -12% | Cap alloc at 15% |
| Acc de-risk | Rolling 12w acc < 48% **AND** 12w avg conf > 80% | **DISABLED 2026-06-09 (M2)** — acc/conf informational only (log, no adjustment) |
| PSI monitor | PSI > 3.0 on 3+ features | Warn (no auto-adjust) |

**OFFICIAL metrics in BRL** (M1, 10-seed, XGBoost 3.2.0, BAGS=160, BCB CDI, OOS window 2022-01-07 -> 2026-04-17, gross — 4 bps ~ -0.6pp CAGR):
- CAGR: **+50.5% ± 0.4%**
- Sortino daily: **3.84 ± 0.05**
- Sharpe excess (daily): **2.35 ± 0.01**
- Max DD daily: **-5.34% ± 0.30%**

*(The old numbers 57.3% / 3.53 / 2.47 / -7.14% were the hybrid BTC USD + CDI BRL
historical reference of the pre-M1 config — sigmoid=15 + acc-derisk.)*

**Realistic live (after 38-trial deflation):** CAGR 20-35% (BRL), Sortino 1.5-2.5,
DD daily -15 to -25%.

**2026 YTD live OOS (105 days, 17 rebals)**: Strategy **+19.67%** vs BTC
**-14.36%** vs CDI **+4.09%** — model trained in Jan/2026, strict OOS.

Full spec: [`../../docs/MODEL_FINAL.md`](../../docs/MODEL_FINAL.md).
Overfit audit: [`../../docs/OVERFIT_TESTS_2026-04-22.md`](../../docs/OVERFIT_TESTS_2026-04-22.md).

---

## Daily Flow

**Every day after 00:00 UTC** (when the daily candles close):

```bash
python scripts/production/run_daily.py
```

Runs automatically:
1. `fetch_raw_data.py` — fetches data from **12+ sources** (incremental)
2. `bootstrap_from_original.py` — hybrid: enhanced base + build_features for new days
3. `generate_signal.py` — generates the day's allocation + applies risk controls

Time: ~2-3 minutes.

### Options:

```bash
python scripts/production/run_daily.py              # normal
python scripts/production/run_daily.py --retrain    # force model retrain
python scripts/production/run_daily.py --full       # full data rebuild
```

---

## What the Signal Shows

```
=================================================================
  SIGNAL — 2026-04-24 (Fri)  [E1-D7 K=60/30/15]
=================================================================
  BTC Price:      $XX,XXX
  Daily Return:   +X.XX%
  Regime:         BULL (K_base=60)
  Prediction:     +X.XXX% (3d return)
  P(up):          XX.X% (confidence: XX%)
  K effective:    XX (base 60 x 0.XX)

  >> Action:      REBALANCE (Friday)
  >> Allocation:  +XX.X% BTC / XX.X% CDI
  Rolling acc 12w: XX.X% (threshold 48%)
  Current DD:     -X.XX% (kill at -12%)

  Last rebalance: 2026-04-17
  Model trained:  2026-01-01
  Next retrain:   2026-07-01 (64 days)
  Is Friday:      >> YES — REBALANCE DAY
  Emergency:      no (threshold: >8%)
=================================================================
```

When a risk control fires (or an informational condition is met), an extra
block appears. Example with the kill switch (the only control that still
adjusts the allocation):

```
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
  RISK MANAGEMENT CONTROLS ACTIVATED
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
  >> KILL SWITCH: DD -12.5% <= -12.0%. Forcing alloc <= 15%
  Original alloc: +XX.X%
  Adjusted alloc: +15.0%
```

The acc de-risk was **DISABLED on 2026-06-09 (M2)**. When its conditions are
met, the system only logs — the allocation does NOT change:

```
  >> ACC INFO: acc 45.2% < 48% AND avg conf 84% > 80% — derisk rule conditions met but rule is DISABLED (M2, 2026-06-09). Alloc NOT adjusted.
```

---

## When to Rebalance

1. **Friday** — scheduled weekly rebalance
2. **Emergency** — when |BTC daily return| > 8% (**close-to-close**)

**Emergency convention (2026-06-09, EMERGENCY OPS in config.py):** the
emergency is detected AND executed **right after the daily candle close
(00:00 UTC)** — NEVER intraday at the moment the threshold is crossed. The
intraday convention costs -5.0pp CAGR / -0.45 Sortino_d.

On all other days: HOLD (keep last Friday's allocation).

**Executing the rebalance (buying/selling) is manual**. The pipeline only generates the signal.

---

## When to Retrain

Automatically **semi-annual** (January and July). To force:
```bash
python scripts/production/run_daily.py --retrain
```

**Important**: do not retrain off the semi-annual schedule without reason —
it breaks comparability with the walk-forward backtest.

---

## Dataset Architecture

`dataset_production.csv` is built in 2 layers:

1. **Historical base** (2019-01-01 to 2026-03-03): `outputs/feature_selection/dataset_enhanced.csv`
   - Original validated dataset (267 features, 2619 days)
   - The V29 features (29) are extracted from here
   - **Never modified** — ground truth

2. **New days** (post 2026-03-03): computed by `build_features.py` from `raw_data.csv`
   - Features aligned with the original pipeline

3. **V36 NEW features** (reserveRisk, funding_rate_ma7, puellMultiple):
   - Backfilled across the entire history via `build_features.py`
   - **Median-fill pre-2022-04-19** (data start), so pre-2022 predictions use fill, not real data

`bootstrap_from_original.py` combines the 3 layers.

---

## Files in This Folder

```
scripts/production/
+-- run_daily.py                  # Single entry point
+-- config.py                     # Parameters + 32 features (K=H1)
+-- fetch_raw_data.py             # Fetches data from 12+ sources
+-- bootstrap_from_original.py    # Hybrid dataset builder
+-- build_features.py             # Computes the 32 features
+-- generate_signal.py            # Generates the daily signal + calls risk controls
+-- backfill_signal.py            # Backfill/catch-up of missed Fridays (AUTO mode)
+-- risk_management.py            # Kill switch + PSI monitor (acc derisk OFF, informational)
+-- dashboard.py                  # Streamlit dashboard (CDI benchmark, daily risk)
+-- training.py                   # Training helpers
+-- walkforward_backtest.py       # Walk-forward OOS validator (re-validation)
+-- INSTRUCTIONS.md               # This file
+-- data/
|   +-- raw_data.csv              # Raw data from the sources
|   +-- dataset_production.csv    # 32 features, hybrid (bootstrap)
|   +-- cached_models.pkl         # 160 reg + 160 cls XGBoost
|   +-- signal_history.csv        # Signal history (feeds DD/acc)
+-- archive/                      # Old backups + experiments
    +-- experiments/              # overfit_test_*, deflated_sharpe, audits
```

---

## Data Sources (12+ sources)

| # | Source | Data | Since |
|---|-------|-------|-------|
| 1 | Binance Spot | OHLCV BTC/USDT | 2019 |
| 2 | Binance Futures | Futures close (basis) | 2019-09 |
| 3 | Binance Futures | **Funding rate (V36)** | 2019-12 |
| 4 | BQ Messari OHLCV | volume_usd (aggregated) | 2019 |
| 5 | BQ Messari Financial | miners_revenue_usd | 2019 |
| 6 | BQ Messari Futures | open_interest, futures_trade_count | 2019 |
| 7 | yfinance | ETH, Gold, Copper | 2019 |
| 8 | FRED | M2, Fed Balance Sheet | 2019 |
| 9 | BGeometrics | NUPL | 2019 |
| 10 | bitcoin-data.com | **Reserve-Risk (V36)** | 2022 |
| 11 | bitcoin-data.com | **Puell Multiple (V36)** | 2022 |
| 12 | DefiLlama | Stablecoin supply | 2019 |
| 13 | CoinMetrics | Hash rate | 2019 |
| 14 | Blockchain.com | Miners revenue (fallback) | 2019 |

**V36 features (2022-)**: pre-history filled with the median of the first 30
available days (median-fill).

**Dependencies**: `FRED_API_KEY` in `.env`, `bq` CLI authenticated for BigQuery.

---

## Re-validate / Audit (quick)

```bash
# Re-validate walk-forward OOS (~30min, compares H1 vs H2)
python scripts/production/walkforward_backtest.py --compare

# Full audit with daily DD (fast, uses existing preds)
python scripts/production/archive/experiments/final_audit_daily_dd.py

# Deflated Sharpe (Bailey-Prado)
python scripts/production/archive/experiments/deflated_sharpe.py

# risk_management smoke test (kill switch / acc / PSI)
python scripts/production/risk_management.py
```

---

## Rollback to V29 (with short)

If you need to go back to the old model (prior to V36/E1): the `.pre_e1`
backups **no longer exist** in the repo — use git history. Find the last
commit before V36/E1 and restore the 3 files:

```bash
git log --oneline -- scripts/production/config.py        # find the pre-V36/E1 commit
git checkout <commit> -- scripts/production/config.py \
    scripts/production/build_features.py scripts/production/fetch_raw_data.py
python scripts/production/run_daily.py --full --retrain
```

---

## Full Rebuild

If data gets corrupted:
```bash
rm scripts/production/data/dataset_production.csv
python scripts/production/run_daily.py --full --retrain
```

---

## Troubleshooting

| Problem | Solution |
|----------|---------|
| FRED empty | Check `FRED_API_KEY` in `.env` |
| BigQuery fails | `gcloud auth login` + `bq ls` |
| bitcoin-data.com 429 (rate limit) | Wait 30s and retry |
| BGeometrics empty | Rate-limited, try again later |
| Model stale | Run with `--retrain` |
| Corrupted dataset | `rm data/dataset_production.csv && run_daily.py --full` |
| V36 features missing | Check that `reserveRisk`, `puellMultiple`, `funding_rate_ma7` are in `raw_data.csv` |
| Kill switch active | DD <= -12%; investigate regime shift, wait for recovery |
| ACC INFO in the log | Acc derisk DISABLED 2026-06-09 (M2) — informational message, alloc does NOT change; check whether features have drifted (PSI) |

---

## Version History

| Version | Date | Change | Sortino | DD daily |
|--------|------|---------|---------|----------|
| V22 | 2026-02 | Baseline 37 features | 4.05 | -13% |
| V23 | 2026-03 | + K=60/30/15, sigmoid=15 | 4.70 | -10.7% |
| V25 | 2026-04-15 | + YoY fixes, 37 features | 4.95 | -10% |
| V29 | 2026-04-18 | Pruning 37->29, fracdiff d=0.3 | 5.84 | -10% |
| V31.7 | 2026-04-19 (AM) | V29 + floor=0 (no short) | 6.19 | -8% |
| E1 D7 (V36) | 2026-04-19 (PM) | + 3 on-chain (reserveRisk, funding_rate_ma7, puellMultiple) | 6.39 | -8.1% |
| **H2** | 2026-04-20 | E1 D7 + K=100/50/20 | 5.61 (4.3y) | -4.0% (weekly) / -9.1% (daily) |
| **H1** | **2026-04-22** | **K=60/30/15 + risk controls (kill switch, acc derisk, PSI)** | **3.53 (daily)** / 7.79 (weekly) | **-7.14% (daily)** / -2.46% (weekly) |
| **M1/M2 (current)** | **2026-06-09** | **sigmoid 15 -> 5, acc-derisk OFF (informational), emergency post-close, official reporting in BRL** | **3.84 (daily, BRL)** | **-5.34% (daily, BRL)** |

Sortino/DD in the H1/M1 rows are reported in **daily** terms (canonical, MODEL_FINAL.md);
H1 on the hybrid pre-M1 reference, M1/M2 on the official BRL 10-seed.
Earlier rows mix daily and weekly (per-version historical docs).

H2 -> H1 migration details: [`../../docs/OVERFIT_TESTS_2026-04-22.md`](../../docs/OVERFIT_TESTS_2026-04-22.md).
