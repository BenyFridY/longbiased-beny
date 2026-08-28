# `src/features/` — Reusable Feature Engineering

**Reusable** feature engineering modules, kept separate from the production
pipeline (`scripts/production/`). They compute market regime indicators and the
risk-free rate (CDI, Brazil's interbank rate / local risk-free benchmark),
consumed when building the train/serving dataset.

## Structure

```
src/features/
+-- macro/
|   +-- cdi_rates.py        # Daily CDI/Selic (BCB) — risk-free rate
+-- regime/
    +-- hurst_features.py          # Hurst exponent (trend vs mean-reversion)
    +-- mean_reversion_features.py # half-life, ADF/KPSS (mean reversion)
    +-- regime_change_features.py  # CUSUM / structural regime change
    +-- trend_features.py          # trend strength and direction
```

## Modules

| Module | Purpose |
|---|---|
| `macro/cdi_rates.py` | Daily CDI rate via the **BCB SGS API** (series 12), with an offline **COPOM fallback**. `build_rf_daily(dates)` — business days accrue, weekends/holidays = 0; compounding `(1+annual)^(1/252)-1` |
| `regime/hurst_features.py` | **Hurst exponent** (R/S analysis) over log-returns: H > 0.5 = trending, H < 0.5 = mean reverting |
| `regime/mean_reversion_features.py` | Reversion **half-life** + stationarity tests (ADF/KPSS) — when to rotate from crypto into fixed income |
| `regime/regime_change_features.py` | **CUSUM** and structural change detection — entry/exit timing |
| `regime/trend_features.py` | Linear trend and trend strength — when to increase crypto exposure |

## Conventions

- Each file exposes a class (`HurstFeatures`, `MeanReversionFeatures`,
  `RegimeChangeFeatures`, `TrendFeatures`) with `feature_names`.
- No look-ahead: features are backward-looking (guaranteed by
  [`tests/test_lookahead.py`](../../tests/README.md)).

> Note: the production CUSUM uses **simple returns** (parity with the training base).
> See `docs/MODEL_FINAL.md` sec 9 (train/serve skew fix).
