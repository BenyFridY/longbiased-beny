# `tests/` — Test suite

Suite that protects the integrity of the production pipeline (**133 tests**). Covers
absence of look-ahead, determinism, train/serving parity, risk controls,
config consistency, and signal logic.

## How to run

```bash
pytest -q                          # full suite
pytest tests/test_lookahead.py     # just the look-ahead property-test
pytest --cov=scripts --cov=src     # with coverage
```

`conftest.py` puts the repo root **and** `scripts/production/` on `sys.path`, so the
tests can import both `scripts.production.*` and the `config`/
`generate_signal` modules used by `walkforward_backtest.py`.

## Files

| File | What it validates |
|---|---|
| `test_lookahead.py` | **Property-test**: perturbs the last row of the raw data and proves that **no past feature changes** — guarantees a strictly backward-looking pipeline (anti-leakage) |
| `test_signal_logic.py` | Signal logic: sizing, regime, confidence scaling, 0-100% clip, rebalance rule |
| `test_risk_management.py` | Risk controls: kill switch (DD <= -12%), acc de-risk (12w < 48%; rule disabled 2026-06-09, tested as OFF), PSI monitor |
| `test_config_consistency.py` | Config consistency (features, parameters, invariants) |
| `test_determinism.py` | Training/inference determinism (same seed -> same result) |
| `test_train_serve.py` | Train vs serving parity (identical features on both paths) |
| `test_cdi_rates.py` | CDI rate (CDI: Brazil's interbank rate, the local risk-free benchmark) (`src/features/macro/cdi_rates.py`): BCB API + COPOM fallback |

## Acceptance criteria

A **green** suite is a prerequisite for any PR and for deployment (see
[`docs/ARCHITECTURE_UX.md`](../docs/ARCHITECTURE_UX.md) AC-5/AC-6 and
[`docs/DEVELOPMENT_GUIDE.md`](../docs/DEVELOPMENT_GUIDE.md) sec 4).
