# User Guide — BTC/CDI Allocation Signal

Project `longbiased`
**Audience:** desk operator / end user who consumes the weekly signal.
**Prerequisite:** environment already installed and configured — see
[`DEPLOYMENT_GUIDE.md`](./DEPLOYMENT_GUIDE.md).

---

## 1. What this product does

Generates an **allocation signal** that says, each week, **what percentage of the
portfolio to keep in Bitcoin (0% to 100%) and the rest in CDI** (Brazil's interbank
rate, the local risk-free benchmark). The signal comes from an ML model (XGBoost
ensemble) that predicts the 3-day BTC return, adjusted for market regime and
confidence, with automatic risk controls. The product **generates the signal**; the
**buy/sell execution is manual** (done by the operator).

---

## 2. Day-to-day operation

### 2.1 Generate the signal

From the repository root, run:

```bash
python scripts/production/run_daily.py
```

Takes ~2-3 minutes (fetches data from 12+ sources, recomputes features, generates
the signal). Run it **every day after 00:00 UTC** (when the daily candles close).
In production this runs on a schedule (cron) — see the Deployment Guide.

> **Debug mode (without re-fetching data):** `python scripts/production/generate_signal.py`
> — uses the existing dataset. Useful only to re-inspect the last signal.

### 2.2 Read the signal

The output has this format:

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

| Field | What it means |
|---|---|
| **Regime** | Market state by SMA50/200: BULL / MILD / BEAR (sets the base aggressiveness K) |
| **Prediction** | Predicted 3-day BTC return (output of the ensemble regressor) |
| **P(up) / confidence** | Probability of an up move (classifier) and the derived confidence |
| **K effective** | Bet-sizing multiplier = regime base K x confidence |
| **>> Action** | **REBALANCE** (execute) or **HOLD** (keep the allocation from the last Friday) |
| **>> Allocation** | **The action to execute:** % in BTC and % in CDI |
| **Rolling acc 12w** | Accuracy over the last 12 weeks (informational — the acc de-risk was disabled on 2026-06-09; see sec 4) |
| **Current DD** | Current cumulative drawdown (kill switch trigger at -12%) |

**The line that matters for acting is `>> Allocation`.**

---

## 3. When to act (rebalance rule)

| Situation | Action |
|---|---|
| **Friday** | **REBALANCE** — adjust the portfolio to the day's `>> Allocation` |
| **Emergency** (\|BTC **close-to-close** daily return\| > 8% on any day) | **REBALANCE** outside Friday |
| Any other day | **HOLD** — keep the allocation set on the last Friday |

> **Emergency convention (2026-06-09):** the trigger is the **close-to-close**
> return of the daily candle. Detect **and** execute right **after the candle
> close (00:00 UTC)** — **never** intraday at the moment the -8% is crossed (the
> intraday convention costs -5.0pp of CAGR / -0.45 of Sortino_d).

Execution (the BTC buy/sell order) is **manual**. The pipeline never moves
capital — it only computes and records the allocation target.

---

## 4. When a risk control fires

If a risk control is triggered, an extra block appears in the output:

```
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
  RISK MANAGEMENT CONTROLS ACTIVATED
!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!!
  >> KILL SWITCH: DD -12.3% <= -12.0%. Forcing alloc <= 15%
```

If the conditions of the old acc de-risk are met, only an informational message
appears (no allocation adjustment):

```
  >> ACC INFO: acc 45.2% < 48% AND avg conf 84% > 80% — derisk rule conditions
     met but rule is DISABLED (M2, 2026-06-09). Alloc NOT adjusted.
```

| Control | When it fires | What the system does | What the operator does |
|---|---|---|---|
| **Kill switch** | Cumulative DD <= -12% | Caps allocation at 15% | Monitor; investigate a regime change. Do **not** manually override without a reason |
| **Acc de-risk** — **DISABLED 2026-06-09 (M2)** | 12w accuracy < 48% **and** 12w average confidence > 80% | Only logs `ACC INFO ... rule is DISABLED (M2, 2026-06-09). Alloc NOT adjusted.` — does **not** reduce the allocation (acc/conf are informational only) | Check feature drift (PSI) |
| **PSI monitor** | PSI > 3.0 on 3+ features | Alert only (no adjustment) | Investigate whether the data sources changed distribution |

The controls are already baked into the displayed `>> Allocation` — you execute the
final number shown; there is no need to recompute.

---

## 5. Automated weekly signal (skill `sinal-semanal`)

To close out the week without running commands by hand, there is the
**`sinal-semanal`** skill (in Claude Code), which runs the pipeline, fills in
`signal_history.csv` on rebalance days (Friday/emergency), catches up missed
Fridays if the data was late, and shows the week's signal. Use it at the end of
each week or whenever you want to "run the pipeline / generate the signal".

---

## 6. The signal log (`signal_history.csv`)

Each rebalance signal is recorded in
`scripts/production/data/signal_history.csv` (date, regime, prediction, P(up),
allocation, effective K, action). This file **feeds the drawdown and rolling
accuracy calculations** — do not delete it or edit it by hand. It is also the
track record evidence base (paper trade phase, and live trading since Aug/2026).

---

## 7. Common problems

| Symptom | Likely cause | What to do |
|---|---|---|
| Signal does not update / stale date | Outdated dataset | `python scripts/production/run_daily.py --full` |
| `Alloc` always 0% | Negative prediction (model in defensive mode) | Normal in BEAR/MILD — not a bug |
| Kill switch active | DD <= -12% | Investigate regime; wait for recovery |
| `ACC INFO ... DISABLED` message | 12w accuracy < 48% (de-risk rule disabled 2026-06-09 — the allocation is **not** adjusted) | Check PSI (feature drift) |
| FRED error / empty BigQuery | Credentials | See the Deployment Guide (API keys section) |

Full troubleshooting: [`scripts/production/INSTRUCTIONS.md`](../scripts/production/INSTRUCTIONS.md).

---

*Model spec: [`MODEL_FINAL.md`](./MODEL_FINAL.md). Detailed technical operation:
[`scripts/production/INSTRUCTIONS.md`](../scripts/production/INSTRUCTIONS.md).*
