# Pre-registered research — negative allocation floor (short)

**Test date:** 2026-06-11 (post-freeze; NOT adopted in production)
**Status:** research note for post-gate discussion · production stays long-only (floor 0)
**Script:** `scripts/production/archive/experiments/short_floor_test_2026_06_11.py`
**Result:** `outputs/results/short_floor_test_2026_06_11.json`

---

## 1. Question

The production model is long-only: `alloc = clip(pred × K_regime × conf, 0, 1)`.
When the prediction is negative, the allocation goes to zero (100% CDI — Brazil's
interbank rate, the local risk-free benchmark). Question: does allowing the
allocation to go **negative** (short BTC) down to a floor improve the result?

Shorting with a negative floor had already been tested and rejected in older
R&D configurations. This re-test was run on the **final M1 configuration** (H1 60/30/15,
sigmoid 5, no derisk, close execution, kill switch active).

## 2. Method

- **Paired across 10 seeds** on the stored predictions
  (`outputs/results/seed_preds_2026_06_09/`) — decision layer only, zero
  retraining. Window 2022-01-07 → 2026-05-29, BRL, **gross**.
- Short mechanics **deliberately optimistic** (if shorting still lost even so,
  the conclusion would be robust): weekly return `a·BTC + (1−a)·CDI` with `a < 0` —
  i.e., short proceeds earning full CDI and **zero
  funding/borrow cost**. Kill switch extended symmetrically (|a| ≤ 15% under DD ≤ −12%).
- Floors tested: 0 (baseline), −10%, −15%, −25%, −50%, −100%.

## 3. Results (BRL, 10 seeds, mean ± std)

| Floor | CAGR | Sortino (d) | Sharpe (d) | Max DD (d) | 2026 YTD |
|---|---|---|---|---|---|
| **0% — long-only (production)** | +48.2% ± 0.3 | 3.73 ± 0.04 | 2.23 | −5.34% | +9.3% |
| **−10%** | +53.1% ± 0.4 | **5.30 ± 0.04** | 2.39 | −5.34% | +10.9% |
| −15% | +55.2% ± 0.5 | 4.98 ± 0.02 | 2.39 | −5.36% | +10.9% |
| −25% | +58.8% ± 0.5 | 4.33 ± 0.02 | 2.32 | −6.56% | +10.9% |
| −50% | +64.0% ± 0.6 | 3.35 ± 0.02 | 2.09 | −9.23% | +10.9% |
| −100% | +64.8% ± 0.6 | 2.60 ± 0.02 | 1.77 | −15.97% | +10.9% |

> Window note: this harness's baseline (48.2%/3.73, cutoff 29/05) differs from
> the canonical headline (50.5%/3.84, cutoff 05/06) only by the window —
> comparisons here are always paired within the same harness.

Paired deltas of **−10%** vs long-only: Sortino **+1.57** (t=200), CAGR
**+4.9pp** (t=133), daily DD **unchanged** (t=−0.4), 2026 **+1.6pp** (t=24).

**Shape of the curve:** CAGR rises monotonically with floor depth;
Sortino peaks at ≈ −10% and falls from there; DD starts deteriorating beyond
−15%. Small short = additional defense; large short = a directional bet that
destroys the mandate's metrics.

**Where the gain comes from (−10%):** bear years — 2022 +14pp, 2025 +5pp, 2026
+1.8pp; 2023 gives back −3.4pp. The model would be short in ~53% of the weeks (the
weeks currently zeroed out), almost always pinned at the floor. Turnover +18%
(cost ~0.7pp vs 0.6pp of CAGR — immaterial).

## 4. Why it was NOT adopted

1. **The mandate is no-short** — a product definition (long-only spot
   vehicles, defensibility before committee/regulator). A negative floor is not
   a parameter; it is a different product (long-short overlay), which requires an
   instrument (perp/futures/borrow) and its own risk approval.
2. **Optimistic assumptions**: zero funding/borrow cost is not realistic; the
   CAGR gain probably survives reasonable costs, but the 5.30 Sortino
   would compress — it needs to be modeled with real funding data before
   any proposal.
3. **Selection risk**: −10% is the peak of a 6-floor sweep on the same
   already-mined window — adopting the maximum of a sweep is the classic
   selection-overfit pattern (+1 trial in the DSR).
4. **Architecture designed for longs**: the regime K (BULL 60 / MILD 30 /
   BEAR 15) makes the most aggressive shorts come out in BULL regime — the most
   dangerous place to be short. It worked in the backtest, but it is fragile by
   construction.
5. **Freeze discipline**: production is frozen for the Q3/2026 gate; the
   paper trade's credibility depends on not touching it.

## 5. Options on the table (post-gate decision)

| Option | What it is | Pros | Cons |
|---|---|---|---|
| **A. Shadow tracking** (recommended) | Starting with the Jul/2026 retrain, log in parallel the allocation the −10% variant would have taken (column/file separate from `signal_history.csv`), without touching production | Zero cost and risk; produces live OOS evidence; breaks neither the freeze nor the mandate | Answer only after months of shadow |
| **B. Documented adoption** | The −10% floor goes in as a dated change, under the project protocol (10-seed validation done; real short costs and mandate sign-off still missing) | Captures the gain immediately if it is real | Breaks the long-only thesis and resets the paper trade/gate clock; premature without modeled costs |
| **C. Discard** | Keep the rejection and do not track it | Simplicity | Throws away a finding with t=200 and intact DD, validated across 10 seeds |

## 6. Pre-registered adoption criteria (research gate)

It only becomes a product-change proposal if **all** of the following hold:

1. The long-only product's Q3/2026 capital gate is **approved** (this research
   does not jump the queue ahead of the main decision);
2. Real short costs modeled (perp funding / spot borrow, with historical
   data) and the −10% variant keeps a **superior paired Sortino** vs the
   long-only net of costs;
3. **≥ 3–6 months of shadow tracking** with superior paired Sortino and DD no
   worse than production;
4. **Sign-off** on the mandate change (long-only → long-short
   overlay) and definition of the short instrument.

## 7. The positive read of the finding

The model's **negative** predictions have economic value even though the model
was never optimized for shorts — additional evidence that the underlying signal
is real (consistent with the 0/1,000,000 permutation), not an artifact of the
long-only construction.
