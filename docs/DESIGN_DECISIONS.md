# Design Decision Rationale (the "why", not just the backtest)

This document explains the **economic and statistical intuition** behind each
model choice — the reasoning you defend in front of an investment committee, **before**
invoking any number. Each section gives: **the choice**, **the conceptual rationale** and, at the
end, one line of **empirical confirmation** (the test merely *confirmed* the intuition,
it did not replace it).

---

## 1. Why rebalance WEEKLY (and on Friday)

**Concept.** The decision frequency should match the **speed at which useful
information arrives** — no more, no less. The features that drive the model
(liquidity macro, on-chain, trend regime) evolve on a scale of **days to
weeks**, not hours. Rebalancing *daily* would mean acting on **noise**:
the signal changes little from one day to the next, but every trade pays cost and
exposes you to whipsaw (in-out-in). Rebalancing *monthly* would be too slow for an
asset that switches regime within a few weeks. **Weekly is the equilibrium point**:
fast enough to capture a regime turn, slow enough that cost and noise do not
erode the alpha.

**Why Friday, specifically.** (i) It is the **end of the information week** — the
decision incorporates everything that happened during the week before fixing the position; (ii) it sets
**weekend exposure deliberately** (crypto trades 24/7, so
"how much to carry on Saturday/Sunday" is a real decision, and it is better to make it
consciously on Friday than to inherit it by inertia); (iii) it is **operationally
clean and auditable** — a single decision per week, on a fixed day, that the desk executes
without ambiguity.

> *Empirical confirmation:* daily rebalancing crushes the Sortino (~2.0 vs ~3.5); Friday beats
> the other weekdays marginally. But the choice comes from the concept, not from the sweep.

---

## 2. Why PREDICT 3 days and HOLD ~7 (horizon != frequency)

This is the most interesting apparent contradiction — and it is **intentional**.

**Concept.** These are two different decisions:
- **Prediction horizon (3 days):** this is where the model has **real edge**. Return
  predictability **decays with the horizon** — predicting 3 days has a
  much better signal-to-noise ratio than predicting 7. At 3 days, momentum and regime still
  carry information; at 7 days, noise already dominates. So we train the model where
  it **can be right**, not where we would like it to be.
- **Action frequency (weekly, ~7 days):** this is where execution is **economical**.

The 3-day prediction works as a **fresh read of current conditions**
(a "nowcast" of the short-term regime): if it is positive and confident, the
**favorable condition tends to persist through the week**. We are not literally
"trading the 3-day return" — we use the 3-day prediction as the **best
available thermometer** of what lies ahead, and we hold the position through the week
because **no materially better information arrives mid-week** that would
justify paying cost to move again.

**Analogy:** you look at the weather forecast for the next 3 days (reliable)
to decide how to dress this week — you do not re-decide every 3 hours, nor
do you try to forecast the weather 7 days out (far too imprecise).

What if something big happens mid-week? That is where the **emergency valve**
comes in (section 3): the "hold for 7 days" is not rigid — it is "hold the week, *unless* a
regime-defining event occurs".

> *Empirical confirmation:* the 3d horizon dominates 2d/5d/7d with the calibrated K; it is the point
> of best signal-to-noise. The predictability-decay intuition comes first.

---

## 3. Why EMERGENCY at 8% (and not 5% or 10%)

**Concept.** The weekly rebalance assumes the world does not change dramatically within
a week. But BTC has **fat tails** — days of +-10% to +-20% that are
**regime-defining**, not noise. Waiting until Friday to react to a *crash* or
*spike* would mean absorbing the worst of the move without acting. The emergency is
**cheap insurance**: it rarely fires, but it captures exactly the days that matter
most for drawdown control.

**Why 8% is the right threshold (conceptually):** it separates "**normal
volatility that the weekly cadence absorbs**" from "**events that demand an
immediate response**". BTC's typical day moves ~2-4%; 5% happens frequently — triggering
there would become near-weekly, bringing back the *overtrading* and *whipsaw* problem that
the weekly cadence solves. Above ~10%, you **miss** important-but-
not-extreme events. **8% is the point where the move stops being absorbable noise and becomes
structural signal** (a ~3-sigma event for BTC). It is a deliberate
asymmetry: near-zero cost (fires rarely), high value (catches what defines the loss).

> *Empirical confirmation:* 3%/5% rebalance too much and worsen the DD; 10% misses
> events; 8% is the "sweet spot". The "signal vs absorbable noise" logic comes first.

---

## 4. Why LONG-ONLY (floor = 0, no short)

**Concept.** For a long-biased mandate, the acceptable worst case is being in **cash
(0% BTC)** — never a short position. Shorting crypto is **asymmetrically
dangerous**: potentially unlimited loss, borrow cost, *short
squeeze* risk, and — most importantly — it goes against the asset's **positive long-term
drift**. Given that BTC's fat tail is mainly to the **upside**, the gain you
would capture by shorting is small relative to the tail risk. Floor = 0 limits the worst
case to "missed gains", never to "the catastrophic loss of a short".

> *Empirical confirmation:* removing the short (floor of -25% -> 0) gave **+0.4 of universal
> Sortino**. But it is also the mandate and the asymmetric-risk logic.

---

## 5. Why REGIME via SMA50/200

**Concept.** The regime filter answers "is the trend up or down?". The
**SMA50/200** crossover (golden/death cross) is the most **simple, robust and
universally understood** trend detector in the market. It is *laggy*
(delayed) on purpose — that makes it **stable**, avoiding *whipsaw* on noise.
Using it to set the K multiplier (aggressive in BULL, defensive in BEAR) is a
form of **strategic context**: the ML gives the tactical view (the prediction), the regime gives
the backdrop (bet more when the trend supports it, less when it does not).
We chose the simple and transparent over something sophisticated (HMM, vol regime)
for **robustness and interpretability** — defensible before a risk committee and
less prone to overfit.

> *Empirical confirmation:* without regime, Sortino drops ~0.7 and DD worsens ~3pp; the HMM
> classified 79% of days as "mild" (useless). Simplicity won.

---

## 6. Why SEMI-ANNUAL RETRAIN (Jan/Jul)

**Concept.** The market evolves, so the model needs to see recent data — but
retraining **too often** (monthly) makes the model **chase recent noise** and breaks
comparability; retraining **too rarely** (never) leaves the model **stale**. Semi-annual
is the balance: frequent enough to adapt to structural change, rare
enough not to chase noise and to keep a model that is **stable and auditable**. Jan/Jul
are clean calendar anchors.

> *Empirical confirmation:* semi beats monthly/quarterly/annual; the retrain accounts for
> ~66% of the Sortino — which is why the frequency choice is handled with care.

---

## 7. Why CONFIDENCE SCALING (sigmoid over the classifier)

**Concept.** Not every prediction deserves the same bet. When the model is
**uncertain** (P(up) ~ 50%), bet little; when it is **confident** (P far from
50%), bet more. This is the **fractional Kelly** intuition: size the bet
by your conviction/edge. The sigmoid maps confidence to a smooth factor that
**never zeroes out** (it always keeps some exposure when the prediction is positive),
avoiding abrupt on-off switching.

> *Empirical confirmation:* confidence adds ~+0.15 Sortino and reduces DD; the sweep
> shows the Sharpe flat over a wide range (the parameter was not overfit).

---

## 8. Why a CONSERVATIVE K (H1 = 60/30/15, and not H2 = 100/50/20)

**Concept.** The K multiplier turns a small prediction (e.g. +1%) into a
meaningful allocation. It is larger in BULL (lean in when the trend favors) and
smaller in BEAR (protect). Between the aggressive (H2) and the conservative (H1), choosing
**H1** is a bet on **robustness**: a smaller multiplier is **less sensitive to
prediction errors and to regime misclassification**. In production the model
**will not be exactly right** — so it is better to **under-bet and be robust** than to
over-bet and depend on the model being right. H2 maximizes return *in the backtest*;
H1 maximizes the **probability that the edge survives live**.

> *Empirical confirmation:* H1 is 38-44% more robust in "frozen train" tests (no
> recent retrain) and has a smaller DD. We traded backtest return for live robustness.

---

## 9. Why XGBOOST (and not deep learning)

**Concept.** The shape of the data dictates the tool. We have **tabular data**, ~30
**engineered** features and a few thousand observations. For that shape,
**gradient boosting dominates** neural networks: it is more **sample-efficient**, more
**robust**, faster and more **interpretable** (feature importance, SHAP).
Deep learning (LSTM/Transformer) shines on raw sequences/text/images and with far
more data — here it would be a sledgehammer that **overfits**. Using the right tool for the
right data shape is an engineering decision, not a fashion one.

> *Empirical confirmation:* LSTM, Random Forest, stacking and meta-learners were
> tested and lost to plain XGBoost.

---

## 10. Why SORTINO as the objective (and squared error, not Huber)

**Concept.** BTC's return distribution is **asymmetric** — the big
moves are to the **upside** (fat right tail). **Sharpe** penalizes *all* the
volatility, **including upside vol** (precisely the gains we want). **Sortino**
penalizes only the **downside**. For a long-biased crypto strategy,
it makes **no** sense to punish upside swings — we want to protect the downside and capture
the upside. Sortino **aligns the objective with the mandate**. By the same logic, we keep
*squared error* (and reject Huber loss): Huber **smooths the tails**, and the upside
tail is exactly where the alpha comes from — smoothing it would throw away the premium.

> *Empirical confirmation:* Huber loss lost ~0.56 of Sortino; the skewness of the
> returns is +3.63 (right tail), confirming that punishing/smoothing the upside is a mistake.

---

## Synthesis

None of these choices was born from a numeric sweep. Each one comes from a **principle**
— matching decision frequency to information arrival (1, 2), treating tail
events as signal rather than noise (3), asymmetric risk (4, 10), robustness over fine-
tuning (5, 6, 8), sizing by conviction (7), and using the right tool for the
data's shape (9). The backtest served to **confirm** that the intuition holds
in the data — not to discover the intuition.

---

*Spec and numbers: [`MODEL_FINAL.md`](./MODEL_FINAL.md). Confirming tests:
[`OVERFIT_TESTS_2026-04-22.md`](./OVERFIT_TESTS_2026-04-22.md). Rejected alternatives:
[`MODEL_FINAL.md`](./MODEL_FINAL.md), section 3.*
