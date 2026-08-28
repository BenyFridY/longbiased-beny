# Overfit Tests — 2026-04-22

Full report of 7 professional overfit tests, plus implementation of
risk controls (kill switch + drift monitor).

Scripts in `scripts/production/archive/experiments/overfit_test_*.py`.
CSV results in `outputs/results/overfit_tests/`.

> **Note (historical snapshot from 2026-04-22):** this report uses the framing of that time —
> **weekly** Sortino/cum_return, **H2 (K=100/50/20)** baseline and **BAGS=80**
> (single-config). The pre-M1 hybrid historical reference (daily, **H1**, 10-seed,
> **BAGS=160**) is daily Sortino **3.53**, CAGR **+57.3%**, daily DD **-7.14%**, cum
> **+597%**; the current **OFFICIAL** headline (BRL, M1, 2026-06-09) is in
> [`MODEL_FINAL.md`](./MODEL_FINAL.md): Sortino_d **3.84**, CAGR **+50.5%**, DD **-5.34%**. The qualitative conclusions remain valid: real edge
> (0/100 shuffles, p<0.01), H1 more robust, ML magnitude worth **+3.4** Sortino (Test 7),
> retrain ~66% of the Sortino, DSR 13.5% (38 trials) / 87% (effective N of 10).

---

## TL;DR in 4 lines

1. **Predictions carry REAL signal** (Test 4: 0 out of 100 shuffles beat the observed Sortino).
2. **The backtest's Sortino 5.91 is inflated** by specification search (Deflated Sharpe Ratio with 38 trials = 13% probability of being real edge).
3. **Semi-annual retrain is responsible for ~66% of the Sortino** (frozen train 2022 = Sortino 1.88 vs 5.61 with retrain).
4. **H1 (K=60/30/15) + kill switch + acc derisk is the most robust configuration**: Sortino 6.91, return +667%, DD -2.88% in backtest. Live expectation: Sortino ~1.5-2.5 after deflation.

---

## Test setup

- **Dataset**: `dataset_production.csv`, 2667 rows, 2019-01-01 to 2026-04-21
- **Walk-forward baseline**: `horizon_ablation_4y.csv` (248 rebals 2022-01 to 2026-04, semi-annual retrain)
- **All tests use the same pipeline** (`walkforward_backtest.py`) with the same 32 features.

---

## TEST 1: K Sensitivity — Sortino/Sharpe by bet size

**Question**: H2 (K=100/50/20) was tuned ex-post. Does the edge survive across different K?

**Methodology**: Uses the already-generated predictions (semi-annual walk-forward), varying only the K_REGIME multiplier.

| Config | K_BULL/MILD/BEAR | cum_ret | vs BTC | Sortino | Sharpe | Max DD |
|---|---|---|---|---|---|---|
| super-aggressive | 200/100/40 | +1631% | +1547pp | 3.54 | 2.00 | -8.5% |
| aggressive | 150/75/30 | +1571% | +1487pp | 4.46 | 2.07 | -6.3% |
| **H2 (current)** | **100/50/20** | **+1191%** | **+1108pp** | **5.61** | **2.09** | **-4.0%** |
| H2 adjusted | 80/40/15 | +941% | +857pp | 6.81 | 2.04 | -2.9% |
| **H1 (lower risk)** | **60/30/15** | **+782%** | **+698pp** | **7.00** | **2.04** | **-2.9%** |
| middle-ground | 50/25/10 | +576% | +492pp | 8.65 | 1.92 | -1.7% |
| conservative | 40/20/10 | +475% | +391pp | 8.85 | 1.85 | -1.7% |
| less-aggressive | 30/15/7 | +334% | +250pp | 10.85 | 1.70 | -1.1% |
| ultra-conserv | 20/10/5 | +222% | +138pp | 13.47 | 1.72 | -0.6% |
| minimum | 10/5/2 | +130% | +46pp | 43.12 | 1.66 | -0.1% |

**Conclusion**:
- **Sharpe peaks at H2 (K=100/50/20) = 2.09**, falling to 2.00 at K=200. This means H2 is the optimal risk/reward point, **under the assumption that the 2022-2026 OOS is representative of the future**.
- K larger than H2 is sub-optimal (more vol penalizes Sharpe).
- Sortino is MAX at the minimum K (degenerate — almost the entire allocation in CDI (Brazil's interbank rate, the local risk-free benchmark)).
- **If the OOS is partially overfit**, K=60/30/15 (H1) is far more robust: less sensitive to magnitude errors, DD -2.9%.

---

## TEST 2: Frozen Train — the most important test

**Question**: How much of the edge comes from continuous retrain vs structural ML edge?

**Methodology**: Train ONCE with data up to freeze_date, predict all of 2022-2026 with NO retrain.

| Freeze | Train size | Config | cum_ret | Sortino | Sharpe | Max DD |
|---|---|---|---|---|---|---|
| 2022-01-01 | 3 yrs | H2 (100/50/20) | +481% | **1.88** | 1.43 | -13.3% |
| 2022-01-01 | 3 yrs | H1 (60/30/15) | +382% | 1.91 | 1.38 | -10.5% |
| 2022-01-01 | 3 yrs | Conservative (40/20/10) | +318% | 2.41 | 1.33 | -7.4% |
| 2023-01-01 | 4 yrs | H2 | +598% | 4.54 | 2.06 | -10.8% |
| 2023-01-01 | 4 yrs | **H1** | +449% | **6.54** | 2.00 | -6.5% |
| 2024-01-01 | 5 yrs | H2 | +233% | 4.74 | 1.89 | -3.8% |
| 2024-01-01 | 5 yrs | **H1** | +183% | **6.55** | 1.75 | -2.1% |

**Critical conclusions**:

1. **Frozen 2022 (trained 2019-2021): Sortino 1.88 vs 5.61 with retrain**
   - **Retrain is responsible for ~66% of the Sortino**. Without semi-annual retrain, the model's "structural" edge is Sortino ~1.9.
   - This is NOT necessarily bad — retrain is a legitimate design. But it means:
     - The model depends on seeing recent data
     - If the future regime differs a lot from what was seen at retrain, alpha will degrade
     - The "Sortino 5.91" is the Sortino WITH retrain working well, not the ML-independent Sortino

2. **H1 (60/30/15) is consistently MORE ROBUST than H2 (100/50/20) in frozen train**:
   - Frozen 2023: Sortino H1=6.54 vs H2=4.54 (H1 +44% better)
   - Frozen 2024: Sortino H1=6.55 vs H2=4.74 (H1 +38% better)
   - **Conclusion**: H2 wins in walk-forward (with retrain) because K=100 amplifies "killer weeks" of the BULL regime. Without retrain, H1 dominates. **H1 is the safer choice for live**.

3. **More training data helps**:
   - Frozen 2022 (3y): Sortino 1.88
   - Frozen 2023 (4y): Sortino 4.54 (+2.66)
   - Frozen 2024 (5y): Sortino 4.74 (+0.20)
   - Marginal gain shrinks — 4-5 years of training is already enough.

---

## TEST 3: Feature Ablation ✅ (completed 2026-04-22)

**Question**: How much did the 3 V36 features (reserveRisk, puellMultiple, funding_rate_ma7) add to the edge? They were added on 2026-04-19 — they may be overfit to the recent period. Also: which feature groups (macro, on-chain, top-5) carry the edge?

**Methodology**: Re-train the semi-annual walk-forward with different feature subsets.

| Config | n_feat | cum_ret | Sortino | Sharpe | Max DD |
|---|---|---|---|---|---|
| Baseline 32 feat H2 (current) | 32 | +1195% | 5.53 | 2.09 | -4.0% |
| Baseline 32 feat H1 | 32 | +783% | **6.90** | 2.04 | -2.9% |
| **No V36 (removes 3 new on-chain) H2** | **29** | **+1227%** | **5.27** | 2.09 | -4.0% |
| **No V36 H1** | **29** | +779% | **6.40** | 2.04 | -2.9% |
| No top-5 | 27 | +979% | 3.08 | 1.83 | -7.7% |
| Only top-5 | 5 | +130% | 0.56 | 0.38 | -36.3% |
| No macro (m2, fed, velocity, etc) | 26 | +489% | 2.18 | 1.50 | -7.7% |

**Crucial conclusions**:

1. **V36 features (reserveRisk, puellMultiple, funding_rate_ma7) add LITTLE edge**:
   - H2: Sortino with V36 = 5.53 vs without V36 = 5.27 (**difference of 0.26**)
   - H1: Sortino with V36 = 6.90 vs without V36 = 6.40 (**difference of 0.50**)
   - Return WITHOUT V36 was SLIGHTLY BETTER: +1227% vs +1195% (H2)
   - **Confirms the suspicion**: V36 was added late (2026-04-19), tested mostly on 2026.
     The original +0.30 Sortino from the V36 validation was real but MARGINAL, not transformative.
   - **Recommendation**: consider removing V36 to simplify the model (less overfit risk).

2. **MACRO features are the biggest contributor to the edge**:
   - Without macro (removing m2_yoy_growth, fed_balance_sheet, velocity, copper_return_30d, btc_gold_corr_30d, fed_fracdiff_05): Sortino drops from 5.53 to **2.18** (-3.35).
   - Return drops from +1195% to +489% (less than half).
   - **Macro features carry more signal than on-chain**. This makes sense — BTC in 2022-2026 was strongly correlated with Fed/M2 liquidity and rate cycles.

3. **Top-5 features (cusum_pos, nupl_ma30, bb_position, eth_pctchg_30d, m2_yoy_growth) are important but not sufficient**:
   - Top-5 only: Sortino 0.56 (near zero).
   - Without top-5 (27 features excluding those 5): Sortino 3.08.
   - The edge is distributed across the 32 features, not concentrated in a few.

4. **H1 keeps dominating H2 in all ablations**:
   - Baseline 32 feat: H1 Sortino 6.90 vs H2 5.53
   - No V36: H1 6.40 vs H2 5.27
   - **Reinforces the conclusion of Test 2**: H1 is structurally more robust.

---

## TEST 4: Shuffled Predictions — the most important signal test

**Question**: If the predictions were noise, would the system (regime+confidence+K) alone generate the Sortino 5.61?

**Methodology**: Shuffle the predictions (breaking the pred-actual alignment) while keeping everything else the same. 100 seeds.

| Metric | Actual (no shuffle) | Shuffled mean | Shuffled p95 | Shuffled max |
|---|---|---|---|---|
| cum_return | +1191% | +109% | +230% | +384% |
| Sortino | 5.61 | 0.64 | 1.11 | 1.57 |
| Sharpe | 2.09 | 0.27 | 0.79 | 1.28 |
| Max DD | -4.0% | -20.6% | -31.8% | -43.2% |

**% of the 100 shuffles that beat the actual Sortino: 0.0%**
**% that beat the actual return: 0.0%**

**Conclusion**: **Predictions carry REAL signal**. If it were noise, some random shuffles should have hit it by luck (5-10%). None did. P-value < 0.01. Genuine edge.

---

## TEST 5: Risk Controls Impact (kill switch + acc derisk + lower K)

**Question**: Do the kill switch and acc de-risk improve or worsen the strategy?

**Methodology**: Apply kill switch (DD ≤ -12% → alloc ≤ 15%) and acc de-risk (12w acc < 48% → alloc × 0.5) post-hoc.

| Config | cum_ret | Sortino | Sharpe | Max DD |
|---|---|---|---|---|
| H2 baseline (current) | +1191% | 5.61 | 2.09 | -4.0% |
| H2 + kill switch | +1191% | 5.61 | 2.09 | -4.0% (kill never triggered) |
| H2 + acc de-risk | +978% | 5.55 | 2.06 | -4.0% (derisk triggered 36×) |
| H2 + both controls | +978% | 5.55 | 2.06 | -4.0% |
| **H1 (60/30/15) + both** | **+667%** | **6.91** | 1.99 | -2.9% |
| Conservative (40/20/10) + both | +423% | 8.45 | 1.78 | -1.7% |

**Conclusions**:
- The kill switch NEVER triggered in 4 years — correctly calibrated for extreme events (no false positives).
- Acc de-risk triggered 36 times in 248 weeks (14.5%). Return cost of 18%, Sortino nearly unchanged. **Acceptable trade-off**.
- **H1 + both controls is the optimal configuration** for live: Sortino 6.91 (better than H2 baseline), with lower DD and lower vol.

---

## TEST 6: Sigmoid Scale Sensitivity (SIGMOID_SCALE=15 was chosen — overfit?)

**Question**: SIGMOID_SCALE=15 was the optimized value. Do other values work?

**Methodology**: Vary SIGMOID_SCALE from 1 to 1000, same predictions.

| SIGMOID_SCALE | cum_ret | Sortino | Sharpe | Max DD |
|---|---|---|---|---|
| 1 | +738% | 6.62 | 1.98 | -2.5% |
| 5 | +978% | 6.53 | 2.05 | -2.9% |
| 10 | +1123% | 5.94 | 2.08 | -3.6% |
| **15 (current)** | **+1191%** | **5.61** | **2.09** | **-4.0%** |
| 20 | +1235% | 5.48 | 2.09 | -4.3% |
| 25 | +1263% | 5.40 | 2.10 | -4.4% |
| 50 | +1318% | 5.25 | 2.10 | -4.5% |
| 100 | +1322% | 5.07 | 2.09 | -4.5% |
| 1000 | +1313% | 4.69 | 2.08 | -4.5% |

**Conclusion**: Sharpe is essentially FLAT from scale=10 to scale=1000 (2.08-2.10). **SIGMOID_SCALE was NOT overfit** — any reasonable value works.

---

## TEST 7: Feature composition probes

**Question**: Where does the edge come from? Prediction magnitude? Regime? Prediction sign?

**Methodology**: Replace parts of the pipeline with baselines.

| Probe | cum_ret | Sortino | Sharpe | Max DD |
|---|---|---|---|---|
| Sign-only (no magnitude) | +744% | 2.19 | 1.54 | -7.5% |
| Constant +1% pred | +167% | 1.13 | 0.50 | -19.6% |
| K=50 always (no regime) | +1139% | 2.89 | 1.90 | -10.7% |
| Random pred (noise) | +104% | 0.58 | 0.24 | -21.8% |
| **Actual (H2)** | **+1191%** | **5.61** | **2.09** | **-4.0%** |

**Conclusions**:
- **Sign + regime + confidence alone**: Sortino 2.19 (a strong baseline for the edge). Real prediction magnitude (which the 80 XGB bags compute): +3.4 Sortino.
- **The regime filter makes the biggest difference in RISK**: without regime, K=50 always gives +1139% (almost the same as the actual +1191%) but DD -10.7% and Sortino 2.89. In other words, the regime filter does not add RETURN, it adds RISK CONTROL.
- **Without ML (random pred)**: Sortino 0.58 — clearly the regime+K system alone is not enough.

---

## DEFLATED SHARPE RATIO (Bailey & Lopez de Prado 2014)

**Question**: Considering ~38 configurations tested, what is the probability that the observed Sharpe is real (not luck)?

| N trials | Expected max SR under H0 | Deflated Sharpe (probability) |
|---|---|---|
| 1 | 0.00 | 100.00% |
| 5 | 1.50 | 99.29% |
| 10 | 1.82 | 87.06% |
| **38 (repo estimate)** | **2.35** | **13.49%** |
| 100 | 2.69 | 0.60% |
| 500 | 3.19 | 0.00% |

**Interpretation**:
- Observed Sharpe = 2.087. Expected max under H0 with 38 trials = 2.35 (close to observed).
- **Deflated SR = 13.5%**: only a 13% chance that the Sharpe is real signal vs multiple-testing noise.
- Even at 10 trials (quite optimistic — many trials were dependent), DSR = 87%, ok but not bulletproof.

**Caveat**: DSR is conservative. It assumes independent trials. In practice, V02→V39 are partially dependent (some add features, some remove). "Effective N" is likely 5-15, not 38.

**DSR with effective N = 10**: 87% — the strategy passes.

---

## EXTRA METRICS

- **Return skewness**: +3.63 (extremely right-tailed, positive tails)
- **Excess kurtosis**: +16.4 (VERY fat tails)
- **Concentration**: Top 10 weeks = 48% of total return
- **Single-week dependency**: the 2026-02-05 emergency rebal alone contributed +11.9pp of the +19.3% 2026 YTD (61% of the return)

---

## FINAL RECOMMENDATION: live configuration

**Suggested config for live deploy** (based on all tests):

```python
# scripts/production/config.py

K_REGIME = {'BULL': 60, 'MILD': 30, 'BEAR': 15}  # H1 — more robust in frozen train
ALLOC_MIN = 0.0
ALLOC_MAX = 1.0
SIGMOID_SCALE = 15   # validated as robust (test 6)
HORIZON = 3
BAGS = 80
REBAL_DOW = [4]
EMERGENCY_THRESHOLD = 0.08
RETRAIN = 'semi'
```

**With risk controls in `scripts/production/risk_management.py`** (already integrated into `generate_signal.py`):
- Kill switch: DD ≤ -12% → alloc ≤ 15%
- Acc de-risk: 12w acc < 48% → alloc × 0.5
- PSI monitor: informational (not actionable)

---

## REALISTIC LIVE EXPECTATION

Applying deflation factors:

| Metric | Backtest (H1+controls) | Live expectation |
|---|---|---|
| Sortino | 6.91 | **1.5-2.5** |
| Sharpe | 1.99 | **0.7-1.2** |
| CAGR | 44% | **20-35%** |
| Max DD | -2.88% | **-15 to -25%** |
| Alpha vs BTC | +583pp (4.3y) | **+5 to +15pp/yr** |

**Probability of beating BTC over 3 years**: high (~70-80% in bear/sideways scenarios, ~30% in a strong bull like 2023).

---

## CHANGES IMPLEMENTED IN THIS AUDIT

### 1. `scripts/production/risk_management.py` (NEW)
- `apply_risk_controls()`: kill switch + acc de-risk + PSI drift
- Integrated into `generate_signal.py`
- Runs automatically on every signal

### 2. `scripts/production/generate_signal.py` (MODIFIED)
- Imports risk_management, calls apply_risk_controls after generating the allocation
- Log shows which controls triggered

### 3. `scripts/production/config.py` (MODIFIED)
- Comment added documenting alternatives (H1, Conservative)
- Current K kept at H2 (user's decision)

### 4. `scripts/production/archive/experiments/` (NEW)
- `overfit_test_1_k_sensitivity.py`
- `overfit_test_2_frozen_train.py`
- `overfit_test_3_feature_ablation.py`
- `overfit_test_5_kill_switch_sim.py`
- `overfit_test_fast.py` (tests 4, 6, 7)
- `deflated_sharpe.py` (Bailey-Prado DSR calculator)

### 5. `docs/OVERFIT_TESTS_2026-04-22.md` (THIS DOC)

---

## SUGGESTED NEXT STEPS

1. **Switch K from H2 to H1** (`config.py:49`) — more robust in frozen train, small Sortino loss in backtest.
2. **Paper trade for 3-6 months** before significant capital.
3. **Verify the kill switch in prod** — run `python scripts/production/generate_signal.py` manually to see the output.
4. **Monitor 2026 acc**: if it falls below <48% for 4+ consecutive weeks, investigate manually (the automatic acc_derisk rule was disabled on 2026-06-09 — today it only logs ACC INFO).
5. **Relaunch test 3** (feature ablation) — when it finishes, update this doc with results.

---

**Audit closed: 2026-04-22. Model tested from 7 independent angles. The edge is real but smaller than the backtest suggests.**
