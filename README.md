<p align="center">
  <img src="docs/assets/banner.svg" alt="longbiased — weekly BTC/CDI allocation via machine learning" width="100%">
</p>

# Long-Biased BTC/CDI — Dynamic Allocation via Machine Learning

![Python](https://img.shields.io/badge/Python-3.13-3776AB?logo=python&logoColor=white)
![XGBoost](https://img.shields.io/badge/XGBoost-3.2.0_(pinned)-EB5424)
![Streamlit](https://img.shields.io/badge/Dashboard-Streamlit-FF4B4B?logo=streamlit&logoColor=white)
![Status](https://img.shields.io/badge/Status-live_(own_capital)-brightgreen)

An ML system that decides **weekly** how much to allocate to Bitcoin vs fixed
income (CDI, Brazil's interbank rate benchmark), under a **long-biased no-short**
mandate and optimized for **Sortino** (downside-risk-adjusted return). Two
XGBoost ensembles (160 regressors + 160 classifiers, 32 features), market regime
via SMA50/200, and an allocation between 0% and 100% scaled by classifier
confidence.

> **Disclaimer**: quantitative research project, now running **live with real
> money — the author's own capital**. Nothing here is investment advice. Backtest numbers come with the usual
> caveats — and the [Known risks](#known-risks-not-eliminated) section lists
> exactly where this can break.

---

## How it works

```
Input:     32 features (technical, macro, on-chain, cross-asset)
Model:     Dual XGBoost (160 regressors + 160 classifiers, bagging)
Target:    BTC return 3 days ahead (regression) + direction (classification)
Regime:    SMA50/SMA200 -> BULL (K=60) / MILD (K=30) / BEAR (K=15)
Sizing:    pred * K[regime] * sigmoid(|P_cls - 0.5| * 5)
Allocation: clip(sizing, 0%, 100%)       # no-short (long-biased mandate)
Rebalance: Friday + emergency (|daily ret| > 8%, executed post-close)
Retrain:   Semi-annual (Jan/Jul), expanding window + 5d purge
Risk:      Kill switch (DD <= -12%) active; PSI monitor informational
```

The intuition: the return forecast sizes the position, the regime caps the
maximum bet size (defensive in BEAR), and classifier uncertainty cuts the
position in half when the model is "on the fence". Negative forecast = 100% CDI.

---

## Results — 4.28-year out-of-sample backtest (BRL)

Validated with 10 independent seeds, walk-forward with purge (Lopez de Prado),
real costs and real CDI (Brazilian Central Bank). Canonical window
2022-01-07 → 2026-04-17:

| Strategy (BRL) | CAGR | Daily Sortino | Excess Sharpe | Daily DD |
|---|---|---|---|---|
| 100% CDI | +12.8% | — | 0.00 | 0% |
| 30% BTC + 70% CDI | +15.6% | 1.03 | — | -20.2% |
| 100% BTC HODL | +12.1% | 0.50 | — | -66.5% |
| **Model (160 bags)** | **+50.5% ± 0.4%** | **3.84 ± 0.05** | **2.35 ± 0.01** | **-5.34% ± 0.30%** |

By year (10-seed average): 2022 **+26.9%** · 2023 **+51.7%** · 2024 **+93.8%** ·
2025 **+37.7%** · 2026 through April **+12.5%** — all positive, including the
2022 bear market.

**Honest live expectation** (after multiple-testing deflation, 38 trials):
CAGR 20-35%, Sortino 1.5-2.5, daily DD -15% to -25%. Even at the floor, it beats
a static 30% BTC allocation on CAGR, Sortino and DD. Validated edge: **0/100
prediction shuffles beat the baseline** (p < 0.01).

---

## 📊 Dashboard

Local dashboard (Streamlit, dark theme) to track the signal and — above all —
**understand the why behind each allocation**:

```bash
streamlit run scripts/production/dashboard.py
```

Opens at `http://localhost:8501`, read-only over the CSVs (does not run the
model). Four tabs:

- **📊 Overview** — current signal, allocation x price x regime (with
  emergencies marked), cumulative performance vs **CDI** (the fair benchmark)
  and BTC, drawdown, and factsheet metrics on a reconstructed daily basis:
  CAGR, % of CDI, vol, Sharpe, Sortino, Calmar, up/down capture, monthly
  consistency vs CDI.
- **🧭 Why this week** — for each rebalance: the formula decomposed into cards
  (regime, forecast, confidence), the **main brake** on the position,
  counterfactual scenarios ("what if it were BULL?", "what without the
  confidence cut?"), neighboring weeks, the realized outcome of the window, and
  a snapshot of the features on that date (historical percentiles).
- **📅 Monthly view** — heatmap of monthly returns (hover compares against CDI
  and BTC) and a rule-generated explanation of why each month was under- or
  over-allocated.
- **📄 Data & help** — full signal table and the explanation of the calculation.

Global period filter (presets + custom range). Colorblind-validated palette,
dark/light.

---

## Quickstart

```bash
git clone https://github.com/BenyFridY/longbiased
cd longbiased
pip install -r requirements.txt

# API keys (the only required one is FRED, free)
cp .env.example .env       # and fill in FRED_API_KEY

# full pipeline: fetch data, compute features, generate the signal
python scripts/production/run_daily.py

# dashboard
streamlit run scripts/production/dashboard.py
```

The repository already ships `signal_history.csv` and `dataset_production.csv`,
so the **dashboard works out of the box**, without running the pipeline.
pandas/numpy/scikit-learn/XGBoost versions are **pinned** — XGBoost training is
not deterministic across versions/CPUs (numbers validated on XGBoost 3.2.0).

### Data sources (12+)

| Source | Data |
|-------|-------|
| Binance Spot / Futures / Funding | BTC OHLCV, basis, funding rate |
| yfinance | ETH, gold, copper |
| FRED | M2, Fed balance sheet |
| BGeometrics / bitcoin-data.com | NUPL, Reserve Risk, Puell Multiple |
| DefiLlama | Stablecoin supply |
| CoinMetrics / Blockchain.com | Hash rate, miners revenue |
| BCB (Brazilian Central Bank) | Real CDI |

---

## Validation rigor

This project treats overfitting as risk #1. Audit with 7 tests:

| Test | Result |
|-------|-----------|
| K sensitivity | H2 (100/50/20) wins the backtest, but H1 is more robust |
| Frozen train (no retrain) | H1 +38-44% better than H2 — hence H1 in production |
| Feature ablation | Macro carries the edge; the on-chain trio is marginal (+0.30) |
| Shuffled predictions | 0/100 shuffles beat the baseline (p < 0.01) — real signal |
| Risk controls | Kill switch never fired in 4 years of backtest |
| Sigmoid scale sweep | Flat from 10 to 1000 — parameter was not overfit |
| Composition | Without ML magnitude, Sortino drops from ~5.6 to 2.19 |

Another ~1,500 configurations tested and discarded across 23 versions —
including HMM, GARCH, LSTM, Kelly, stop-loss, Fear & Greed, Google Trends and
9 extra Messari features (all made it worse). Full history in
[`docs/`](./docs/) and [`docs/archive/pipelines/`](./docs/archive/pipelines/).

---

## Known risks (not eliminated)

- **Drastic regime shift** — semi-annual retrain can be slow to adapt; the kill switch covers this only partially
- **Multiple testing** — real-world Sortino should be ~2x lower than the backtest
- **Concentration** — top 10 weeks = 48% of the return; missing 2-3 = half the alpha
- **Marginal on-chain features** — may not hold up live
- **Costs** — above 25 bps per rebalance, ~4pp of CAGR are lost

---

## Project structure

```
longbiased/
+-- scripts/production/          ** ACTIVE PIPELINE **
|   +-- run_daily.py             Single entry point (data -> features -> signal)
|   +-- generate_signal.py       Signal with risk controls
|   +-- dashboard.py             Streamlit dashboard (dark, CDI benchmark)
|   +-- config.py                K=60/30/15, no-short, 32 features
|   +-- fetch_raw_data.py        12+ data sources
|   +-- build_features.py        Engineering of the 32 features
|   +-- risk_management.py       Kill switch + PSI monitor
|   +-- walkforward_backtest.py  Walk-forward OOS validator
|   +-- data/                    signal_history.csv, dataset_production.csv
+-- src/features/                Reusable feature engineering (macro, regime)
+-- tests/                       133 tests (incl. look-ahead property test)
+-- docs/                        Canonical spec, audits, guides
+-- .streamlit/config.toml       Dashboard dark theme
```

Key documents: [`docs/MODEL_FINAL.md`](./docs/MODEL_FINAL.md) (canonical spec),
[`docs/OVERFIT_TESTS_2026-04-22.md`](./docs/OVERFIT_TESTS_2026-04-22.md)
(audit), [`docs/DESIGN_DECISIONS.md`](./docs/DESIGN_DECISIONS.md) (why each
choice), [`scripts/production/INSTRUCTIONS.md`](./scripts/production/INSTRUCTIONS.md)
(operations).

---

*Research project by Beny Frid. Code and results published for educational
purposes — this is not investment advice.*
