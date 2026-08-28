# Final Model — updated 2026-06-09 (M1, official reporting in BRL)

**Status**: In production — **LIVE with real capital (the author's own)** since
Aug/2026 — with config **M1** = H1 + **sigmoid=5** +
**no acc-derisk** + emergency executed **post-close daily**. Changes validated
on 10 seeds (section 9, 2026-06-09 entry); kill switch and PSI remain;
acc/conf become informational. **Official reporting currency: consistent BRL**
(BTC leg = USD price × USDBRL; cash leg = CDI, Brazil's interbank rate / local risk-free benchmark).
**Metrics validated on 10 seeds, Intel Ultra 9, XGBoost 3.2.0** (pinned in requirements.txt).
**Old pre-2026-04-28 numbers (single-seed on a different machine) are NOT reproducible** —
see the change history in section 9.

> **OFFICIAL M1 HEADLINE (BRL, 10 seeds, GROSS — 4 bps ≈ -0.6pp CAGR):**
> canonical window 2022-01-07 → 2026-04-17:
> **CAGR +50.5% ± 0.4 | Sortino daily 3.84 ± 0.05 | Sharpe excess daily 2.35 |
> Max DD daily -5.34% ± 0.30 | cum +478%**
> Per-year: 2022 +26.9 / 2023 +51.7 / 2024 +93.8 / 2025 +37.7 / 2026(Apr) +12.5 — all positive.
> Full window through 2026-05-29: CAGR +48.2 ± 0.3, Sortino_d 3.73, DD -5.34%, 2026 YTD +9.3%.
> BRL benchmarks (canonical window): CDI +12.8% CAGR; BTC HODL +12.1% (DD -66.5%);
> 30/70 +15.6% (DD -20.2%). Source: `outputs/results/m1_brl_canonical_2026_06_09.json`.
>
> The HYBRID numbers (BTC in USD + CDI in BRL) in the sections below (e.g. CAGR +57.3 /
> Sortino 3.53 with derisk and sigmoid=15) remain as a historical reference for the
> previous configs (M2/M3) — they are NOT the official headline.

---

## 1. Final Configuration (file: `scripts/production/config.py`)

```python
K_REGIME = {'BULL': 60, 'MILD': 30, 'BEAR': 15}   # H1 — robust in frozen train
ALLOC_MIN = 0.0          # no-short
ALLOC_MAX = 1.0
SIGMOID_SCALE = 5        # 15 -> 5 on 2026-06-09 (M1): +0.34 Sortino_d, -1.55pp DD_d,
                         # same Sharpe, -6.1pp CAGR (10-seed paired)
HORIZON = 3              # 3 days forward
BAGS = 160               # 2026-04-29: 80 → 160 (7× lower variance across seeds)
REBAL_DOW = [4]          # Friday
EMERGENCY_THRESHOLD = 0.08  # >8% move (close-to-close) — EXECUTE POST-CLOSE, not intraday
RETRAIN = 'semi'         # Jan + Jul
# risk_management.py: ACC_DERISK_ENABLED = False (2026-06-09); kill switch active
```

**32 features** (E1 D7: V29 base 29 + V36 on-chain 3).
**Active risk controls**: kill switch and PSI monitor; acc derisk DISABLED 2026-06-09 (informational) — in `risk_management.py`.

---

## 2. FINAL Performance — 10 canonical seeds (2026-04-28)

**Period**: 2022-01-07 → 2026-04-17 (4.28 years OOS, 248 rebals)
**Method**: walk-forward expanding-window, semi-annual retrain, no cost applied

### Hybrid headline (BTC USD + CDI BRL), gross pre-cost, 160 bags, with acc-derisk, 10-seed, BCB CDI — pre-M1 config (sigmoid=15), historical reference:

| Metric | Value | Report as |
|---|---|---|
| **CAGR** | **+57.3%** | +57.3% ± 0.3pp (10-seed std) |
| **Sortino daily** | **3.53** | 3.53 ± 0.06 (7x lower variance than 80 bags) |
| **Sharpe excess (daily)** | **2.47** | 2.47 ± 0.01 (weekly: 1.94 ± 0.02) |
| **Max DD daily** | **-7.14%** | -7.14% ± 0.25% |
| cum_return | +597% | +597% ± 7pp |

Note: BAGS increased from 80 → 160 on 2026-04-29. Mean metrics nearly identical,
but variance across seeds dropped 7× — the strategy is much more predictable in live.

### Comparison over the same period:

| Strategy | CAGR | Sortino daily | Sharpe excess | Max DD daily |
|---|---|---|---|---|
| 100% CDI | +13.0% | ∞ | 0.00 | 0% |
| 30% BTC + 70% CDI | +17.0% | 1.13 | 0.30 | -21.7% |
| 100% BTC HODL | +15.5% | 0.56 | 0.30 | -66.7% |
| **H1 pre-M1 (hybrid BTC USD + CDI BRL, gross, 160 bags)** | **+57.3%** | **3.53** | **2.47** | **-7.14%** |

### 2026 YTD live OOS (Jan 1 → Apr 17, 17 rebals)

Model trained on 2026-01-01 — 3.5 months of **strict out-of-sample**:

| | Strategy | BTC B&H | CDI |
|---|---|---|---|
| Return (105 days) | **+19.67%** | -14.36% | +4.09% |
| Annualized CAGR | **+86.7%** | -41.7% | +14.9% |
| Excess vs BTC | — | +34.0pp | — |

The top 3 rebals of 2026 contributed 100% of the YTD return (concentration typical of
regime/momentum strats).

**Why H1 and not H2 or Conservative?**
- vs H2: accepts a lower CAGR in exchange for +38-44% Sortino in frozen-train, -14% DD, robust to regime shift
- vs Conservative: accepts +12% DD in exchange for +31% CAGR, nearly identical Sortino
- H1 is the **"sweet spot"** — Sharpe excess 1.93 close to the peak

---

## 3. Audit of each parameter — what is right vs wrong

> **Note:** the numbers in this section (sigmoid/confidence/regime sweeps: Sortino ~3.56,
> DD ~-7.87% etc.) come from an **older single-config sweep**, used to
> compare PARAMETERS against each other. They are NOT the headline — the pre-M1
> hybrid historical reference is the one in section 2 (Sortino daily 3.53, DD -7.14%),
> and the OFFICIAL headline is the BRL M1 at the top of the doc (Sortino_d 3.84, DD -5.34%).
> Use this section for the relative trade-offs, not for the absolute values.

### 🟢 K = 60/30/15 (H1) — CORRECT

**Evidence in favor:**
- Sharpe 2.48 — near the top of the curve (K=50 peaks at 2.55, negligible difference)
- DD -7.87% — 14% better than H2
- **Frozen train 2023**: Sortino H1=6.54 vs H2=4.54 (+44%)
- **Frozen train 2024**: Sortino H1=6.55 vs H2=4.74 (+38%)
- Calmar 8.28 — excellent

**What is "wrong" (or at least questionable):**
- Still amplifies predictions 60x in BULL — a pred of +1.67% already clips at 100% alloc
- H1 was chosen because the frozen test showed dominance, but that test was also ex-post
- **We have no guarantee** that K=60 is the optimum for TRULY OOS data (2026+ live)

**Verdict**: K=60/30/15 is **the best reasonable choice**. Viable alternative if you want more safety: K=40/20/10 (Conservative).

### 🟡 SIGMOID_SCALE = 15 (config audited on 2026-04-22; current is 5 since 2026-06-09) — SUBOPTIMAL BUT OK

**Sensitivity test (K=H1, daily DD):**
| sigmoid | CAGR | Sortino | DD |
|---|---|---|---|
| 1 | +47.7% | **4.07** | -5.65% |
| 5 | +57.7% | 3.81 | -6.73% |
| 10 | +63.8% | 3.63 | -7.46% |
| **15 (pre-M1; current is 5 since 2026-06-09)** | **+66.5%** | **3.56** | **-7.82%** |
| 25 | +69.1% | 3.51 | -8.12% |
| 100 | +71.4% | 3.42 | -8.92% |

**What is right:**
- Sharpe peak area (2.53 at sigmoid=15, 2.54 at sigmoid=5-10) — difference < noise
- Any sigmoid 5-25 works well

**What is wrong/questionable:**
- Sigmoid=15 is **NOT the Sortino optimum** — sigmoid=1 gives Sortino 4.07 (+14% better)
- Sigmoid was chosen to maximize RETURN, not Sortino
- Sigmoid=5 would be more defensive: Sortino 3.81 vs 3.56, DD -6.73% vs -7.82%

**Recommended alternative**: **sigmoid=5** (gives up 9pp CAGR, gains 0.25 Sortino, -1.1pp DD). **ADOPTED on 2026-06-09 (M1)** after paired 10-seed validation (+0.34 Sortino_d, t=58) — see the changelog in section 9.

### 🟢 CONFIDENCE SCALING — CORRECT (modestly)

**Test:**
| Config | CAGR | Sortino | DD | avg alloc |
|---|---|---|---|---|
| WITH confidence (current) | +66.5% | **3.56** | -7.82% | 15.5% |
| WITHOUT confidence | +76.0% | 3.41 | -9.02% | 17.7% |

**What is right:**
- Confidence adds **+0.15 Sortino** and reduces DD by 1.2pp
- Costs 9.5pp CAGR — acceptable trade-off
- Design aligned with fractional Kelly (validated in the quant literature)

**What is questionable:**
- Small Sortino gain — may be noise
- P(up) may not be well calibrated — model outputs may be overconfident
- The benefit was already "absorbed" in the ex-post tests

**Verdict**: keep confidence active. Small but positive benefit, aligned with theory.

### 🟢 REGIME DETECTION (SMA50/200) — CORRECT (essential)

**Evidence:**
- Without regime filter (K=50 flat): Sortino 2.89, DD -10.7%
- With regime: Sortino 3.56, DD -7.87%
- **Regime adds +0.7 Sortino and reduces DD by 3pp**

**What is right:**
- Effective filter — removes exposure in the BEAR regime
- Crucial component of the 57.7% time-in-CDI that characterizes the model

**What is questionable:**
- SMA50/200 has a known LAG (20-50 days)
- Whipsaws in choppy regimes (e.g. Oct 2025 BULL->MILD->BEAR in 4 weeks)
- The model uses ONLY SMA50/200 — it could be complemented with a volatility regime

**Verdict**: keep, but consider adding a vol filter as a future overlay.

### 🟢 HORIZON = 3 — CORRECT

**Evidence (horizon_ablation_4y.csv):**
- H=3: Sortino 5.61 (weekly)
- H=7 same K: Sortino 2.32 (weekly)
- H=7 scaled K: Sortino 3.80 (weekly)
- H=3 dominates with same data

**Verdict**: H=3 is robust. Do not touch.

### 🟢 BAGS = 160 — VALIDATED 2026-04-29

The old V22 tested 40/80/120/160 (USD, no cost) and concluded 80 was optimal.
Re-validated on 10 seeds (BRL, BCB CDI, gross): **160 bags wins on
stability**. Mean Sortino daily nearly identical (80: 3.51 vs 160: 3.53), but
the across-seed std drops from **0.10 to 0.06**. DD is also more stable.
Cost: 2× training time per cutoff. Adopted in production.

### 🟢 EMERGENCY_THRESHOLD = 8% — CORRECT

The emergency rebal captured +11.9pp on 2026-02-05 alone. Historical calibration valid.

### 🟡 RETRAIN = semi-annual — OK BUT DEPENDENT

**Frozen train tests showed:**
- Model frozen in 2022: Sortino 1.88 (vs 5.61 with retrain)
- **66% of the Sortino comes from the retrain**

**What is right:**
- Semi-annual is better than annual, monthly, quarterly, triggered
- Validated in retrain_parallel_agg.csv (5-seed stability)

**What is questionable:**
- Strong dependence on retrain suggests regime adaptation
- If the regime changes DRAMATICALLY in 2026+, semi may be too late

**Verdict**: keep semi-annual; the kill switch covers abrupt regime shift (the acc derisk was disabled on 2026-06-09 — acc/conf informational only).

---

## 4. Cost Stress Test — H1 is ROBUST to costs

| Cost per rebal | CAGR | Sortino | DD |
|---|---|---|---|
| 0 bps (gross) | +59.0% | 3.52 | -7.13% |
| **4 bps (current realistic BRL)** | **+58.4%** | **3.51** | **-7.15%** |
| 8 bps | +57.8% | 3.51 | -7.18% |
| 15 bps | +56.6% | 3.50 | -7.23% |
| 25 bps | +55.0% | 3.48 | -7.30% |
| 50 bps (pessimistic) | +51.0% | 3.42 | -7.50% |

**Conclusion**: even at a pessimistic 50 bps, CAGR 51% and Sortino 3.42. **Costs are not a bottleneck**.

The current cost changed from 8 bps -> 4 bps on 2026-04-29 (BRL realism: BTC/BRL spreads
on local exchanges turned out smaller than the initial conservative estimate).

---

## 5. Realistic Live Expectation (after multiple-testing deflation)

| Metric | Backtest H1 pre-M1 (hybrid, 10-seed) | **Realistic live (BRL)** | vs static 30% BTC | vs 100% BTC |
|---|---|---|---|---|
| CAGR | +57.3% | **+20-35%** | +17% (wins) | +15.5% (wins) |
| Sortino daily | 3.53 | **1.5-2.5** | 1.13 (wins) | 0.56 (wins) |
| Sharpe excess (w) | 1.94 | **0.7-1.0** | 0.30 (wins) | 0.30 (wins) |
| DD daily | -7.14% | **-15 to -25%** | -22% (≈ tie) | -67% (wins) |

**Bottom line**: even in the worst live scenario, H1 should **beat static 30% BTC** in CAGR (~10pp more), Sortino (1.5x), and DD (equal or lower).

**2026 YTD live validation**: +19.67% vs BTC -14.36% over 105 days OOS — above
the expected range, but concentrated in 3 rebals (top 3 = 100% of the return).

---

## 6. What can go wrong (risks not eliminated)

### 🔴 High impact
- **Drastic regime shift** (e.g. BTC becomes a purely macro-driven asset) — semi-annual retrain may be slow, kill switch covers it partially
- **Multiple-testing overfit** — 38+ trials → the real Sortino may be 2x lower than observed
- **Concentration in a few weeks** — top 10 weeks = 48% of the return. Missing 2-3 of them = half the alpha

### 🟡 Medium impact
- **V36 features noise** — ablation showed +0.5 Sortino, within noise. May vanish in live.
- **Accuracy drift** — 2026 YTD dropped to 47% (below coinflip). Acc derisk does NOT trigger (DISABLED 2026-06-09, informational); if it persists, evaluate manually.
- **Real BRL costs** — if > 25 bps, loses 4pp CAGR but still good

### 🟢 Low impact
- External API outage (pipeline detects NaN, median-fill saves it)
- Seed instability (10-seed validation Sortino std 0.07 — stable)

---

## 7. Deploy checklist — Current state

- [x] H1 config applied in `config.py:45`
- [x] Risk management integrated in `generate_signal.py` (kill switch + PSI; acc derisk OFF since 2026-06-09)
- [x] Pipeline runs without error (`python scripts/production/generate_signal.py`)
- [x] Model cache preserved (K is a post-prediction multiplier, no retrain needed)
- [x] Signal output updated: `[E1-D7 K=60/30/15]`
- [x] Rolling acc 12w displayed (current 58.3%, threshold 48%)
- [x] Current DD displayed (current 0%, kill at -12%)
- [x] PSI monitor displayed (info only, does not trigger derisk)

**Deploy APPROVED for live**, with the following recommendations:

### Pre-deploy (by 2026-04-25)
1. [x] Paper trade for 3-6 months before committing significant capital — done; live with the author's own capital since Aug/2026
2. [ ] Set up cron: `python scripts/production/run_daily.py` daily
3. [ ] Define an email alert if the kill switch triggers

### Semi-annual (next: 2027-01-01)
4. [x] First retrain executed (Jul/2026, cut 2026-07-05); on the next one, verify that the new model beats the walkforward OOS
5. [ ] Review PSI top features — if they changed a lot, investigate

### In case of trouble
- If acc 12w < 48% for 4+ weeks: **acc derisk does NOT trigger** (DISABLED 2026-06-09, M2) — it only logs info, alloc is NOT adjusted
- If total DD <= -12%: **kill switch triggers automatically** (alloc cap 15%)
- Manual override: edit `config.py` and restart

---

## 8. Audit scripts (run if anything looks off)

```bash
# Re-validate walkforward OOS (~30min)
python scripts/production/walkforward_backtest.py --compare

# Full daily audit (fast, uses existing preds)
python scripts/production/archive/experiments/final_audit_daily_dd.py

# Deflated Sharpe (Bailey-Prado)
python scripts/production/archive/experiments/deflated_sharpe.py

# Kill switch simulation
python scripts/production/archive/experiments/overfit_test_5_kill_switch_sim.py

# Show the current signal
python scripts/production/generate_signal.py
```

---

## 9. Change history

### 2026-04-22 — H1 deploy + risk controls
1. **K_REGIME: H2 (100/50/20) -> H1 (60/30/15)** — `config.py:45`
   - Reason: frozen train tests showed H1 with 38-44% more Sortino when the model is tested without a recent retrain
2. **New module `risk_management.py`** — kill switch + acc derisk + PSI monitor
3. **Integration into `generate_signal.py`** — alloc adjusted automatically, log shows the controls
4. **7 overfit test scripts** in `scripts/production/archive/experiments/overfit_test_*.py`
5. **Documentation in `docs/OVERFIT_TESTS_2026-04-22.md`** and this doc

### 2026-04-28 — Metric reconciliation + stability

1. **10-seed validation run** — replaces the old single-seed numbers:
   - Old: CAGR +65.2%, Sortino 3.61, DD -7.87% (single-seed, old machine)
   - New (BAGS=80): CAGR +56.8% +/- 0.3%, Sortino 3.51 +/- 0.10, DD -7.15% +/- 0.29% (10 seeds)
   - Re-validated 2026-05-30 (BAGS=160, BCB CDI, gross): CAGR +57.3% +/- 0.3%, Sortino daily 3.53 +/- 0.06,
     Sharpe daily 2.47 +/- 0.01 (weekly 1.94), DD daily -7.14% +/- 0.25% (lower variance: std 0.10 -> 0.06)
2. **XGBoost pinned** in `requirements.txt`: `xgboost==3.2.0`
   - Reason: XGBoost training is non-deterministic across CPUs and minor versions
   - The old numbers were generated on a different machine — not reproducible without identical hardware
3. **5 additional tests (all rejected)**:
   - Huber loss: worse (-0.56 Sortino) — BTC's fat tails are on the UPSIDE, the alpha comes from the squared error
   - Drop V36 features: technical tie — kept for downside protection
   - Vol regime overlay: too marginal
   - Acc derisk variants (ramp, conf-weighted, vol-conditional): only conf>0.80 marginal
   - Quantile regression sizing: ALL variants are worse (q50, Kelly, hybrid) — degrades the upside
4. **2026 YTD validation**: +19.67% vs BTC -14.36% over 105 days strict OOS (model trained Jan/2026)
5. **Repo cleanup**: old docs archived, obsolete scripts zipped, 5 zips in `archive/`

### 2026-06-09 (part 2) — M1 adopted: sigmoid 15 → 5 + official reporting in BRL

User decision the same day, after the grid's 10-seed validation: adopt the
version with the **highest Sharpe (2.43) and highest Sortino (3.96 hybrid / 3.84 BRL)**.

1. **`SIGMOID_SCALE = 5`** (`config.py`): paired on 10 seeds, +0.34 Sortino_d
   (t=58), -1.55pp DD daily, same Sharpe, cost -6.1pp CAGR. Post-prediction dial
   — the model cache is unchanged (the fingerprint covers only features/BAGS/HORIZON/
   XGB_PARAMS). With sigmoid=5 the old derisk's conf-gate would never exceed
   0.80 — consistent with turning the derisk off (part 1).
2. **Official reporting becomes consistent BRL** (BTC×USDBRL + CDI):
   M1 headline on the canonical window: **CAGR +50.5% ± 0.4, Sortino_d 3.84 ± 0.05,
   Sharpe_d 2.35, DD_d -5.34%**, all years positive. Hybrid (internal/historical
   reference): CAGR 50.2%, Sortino_d 3.96, DD -5.55%.
   Script: `archive/experiments/m1_brl_canonical_2026_06_09.py`.
3. `walkforward_backtest.csv` regenerated under M1; `signal_history.csv` was NOT
   rewritten (living record — old rows reflect the config in effect at the time;
   M1 applies from the next signal onward).
4. Tests: 133 green (test_config_consistency and test_signal_logic updated).
5. Post-deflation live expectation (BRL): CAGR 20-35%, Sortino 1.5-2.5,
   DD daily -15 to -25%.

### 2026-06-09 (part 1) — M2: acc-derisk turned off + emergency post-close (10-seed validation)

Variant grid paired over the canonical walkforward + a fresh dump of
predictions from 10 seeds (full window 2022-01 → 2026-06). Scripts:
`archive/experiments/{variant_grid,multiseed_eval,seed_preds_dump}_2026_06_09.py`;
results in `outputs/results/{variant_grid,multiseed_eval}_2026_06_09.json`.

1. **Acc-derisk TURNED OFF** (`risk_management.py: ACC_DERISK_ENABLED=False`):
   10-seed paired, the rule cost **+2.2pp CAGR and +0.08 Sortino_d with IDENTICAL
   max DD** (t=38.8/8.4) — it never reduced drawdown in 4.4 years, it only cut
   good weeks (2026: +10.5% without vs +6.5% with). Acc/conf monitoring
   continues to be reported (informational). Kill switch and PSI unchanged.
2. **Emergency: detect AND execute right after the close of the daily candle
   (00:00 UTC)** — do not trade intraday at the -8% crossing. Test of the 3
   execution conventions: intraday-threshold costs **-5.0pp CAGR / -0.45
   Sortino_d** vs post-close (on crash days the price keeps falling after the
   trigger; waiting for the close buys the dip cheaper). A 24h delay (worst
   case) costs the same ~5pp — executing minutes after the close ≈ the backtest
   convention. **Under honest execution the emergency remains positive vs Fridays-only**
   (+0.13 Sortino_d, +0.5pp CAGR, t=13.5) — kept as a risk control;
   the old "+93pp" was mostly an execution artifact.
3. **Consistent BRL (BTC×USDBRL + CDI)**: the model holds up — M2 in BRL:
   CAGR 54.6% / Sortino 3.34 / DD -6.83% (~2-3pp of CAGR below the hybrid;
   the BRL appreciated 5.57→5.20 over the window). The canonical headline is the
   HYBRID (BTC in USD + CDI in BRL) — label corrected.
4. **Confidence head repairs all rejected**: signed gating (3.41), OOS isotonic
   recalibration (3.43), retiring the head (3.49/DD -8.1%) — all
   worse than the 3.56 baseline. sigmoid=5 remains validated as the defensive
   candidate (So_d 3.96 / DD -5.55% / CAGR 50.2%) for the decision at the July
   retrain (M1).
5. Tests: 133 green (new: `test_acc_derisk_disabled_by_default`).

### 2026-05-31 — Code audit (Batch A + partial Batch B) + test suite

1. **Batch A** (no prediction change): look-ahead fix in the fetch
   (`utcnow().timestamp()` was +3h local -> `time.time()`/UTC), dead code,
   doc consistency, unified headline, pinned deps, cache fingerprint.
2. **Batch B — CUSUM train/serve fix**: `build_features.py` now computes
   cusum_pos/cusum_neg with SIMPLE returns (same as the training base
   `add_regime_features.py`); it previously used log returns -> fixes the train/serve
   skew and the discontinuity at the 2026-03-03 seam.
   - Re-validated (10-seed, BAGS=160, BCB CDI, gross): CAGR **+57.2% +/- 0.4%**,
     Sortino daily **3.52 +/- 0.06**, Sharpe daily 2.47, DD daily -7.14%, cum +597%.
   - **Within noise** vs pre-fix (3.53) — no regression; the real value is
     feature consistency in live. Headline 3.53 +/- 0.06 still covers it.
3. **Batch B — bfill leak (source fix)**: removed `.ffill().bfill()` ->
   `.ffill()`/`.fillna(0)` in `build_dataset.py` and `add_extra_features.py` (the bfill
   filled leading NaNs with a FUTURE value). Only affects future rebuilds of the
   frozen base; the current `dataset_enhanced.csv` was not rebuilt (impact limited
   to the pre-2022 warmup, inside the training set).
4. **Test suite** (the repo had none): `tests/`, 132 green tests,
   incl. a property test proving that `build_features` is strictly backward-looking.
5. **Pending (Batch B/C)**: on-chain reporting lag (recommended to test a 1d shift),
   kill-switch DD window and acc-horizon (defensible as they are), legacy cleanup.

---

## 10. Executive Summary in 5 lines

1. **Model**: XGBoost ensemble predicts BTC 3d, SMA50/200 regime + sigmoid confidence choose the bet size, Friday rebal + emergency. **The edge is REAL** (0 of 100 shuffles beat the baseline at p<0.01).
2. **Final config (M1, 2026-06-09)**: K=60/30/15 (H1), sigmoid=5, 32 features, squared error loss, kill switch at -12% DD; no automatic acc-derisk (DISABLED, informational).
3. **OFFICIAL 4.28y backtest (BRL, M1, 10 seeds, BAGS=160, BCB CDI, gross)**: CAGR **+50.5% +/- 0.4%**, Sortino daily **3.84 +/- 0.05**, Sharpe excess daily **2.35 +/- 0.01**, DD daily **-5.34% +/- 0.30%**. (Historical hybrid reference BTC USD + CDI BRL, pre-M1: 57.3% / 3.53 / 2.47 / -7.14%.)
4. **2026 YTD live OOS** (105 days, 17 rebals): **+19.67% vs BTC -14.36%** — +34pp excess.
5. **Realistic live (post-deflation)**: CAGR 20-35% (BRL), Sortino 1.5-2.5, Sharpe excess 0.7-1.0, DD daily -15 to -25%.
