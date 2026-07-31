"""
Align cached_models.pkl with the semi-annual retrain schedule.

When the cache is retrained off-schedule (e.g., a fresh clone has no cache and
run_daily.py retrains with data up to today), backfill_signal.py refuses the
missed Fridays for look-ahead and the walk-forward discipline breaks. This
script trains the ensemble EXACTLY like generate_signal.py but on the dataset
filtered to date <= cutoff, then saves it as the active cache (with the current
config fingerprint, so generate_signal.py will NOT force a retrain).

Recipe for the recurring retrain/backfill collision (last hit: 2026-08-20):
    python scripts/production/archive/experiments/align_cache_to_schedule.py --cutoff <data>
    python scripts/production/backfill_signal.py          # fills missed Fridays
    # keep this cache deployed until the next scheduled retrain (Jan/Jul)

Usage:
    python .../align_cache_to_schedule.py                    # last scheduled cutoff (Jan 1 / Jul 1)
    python .../align_cache_to_schedule.py --cutoff 2026-07-05
"""
import argparse
import pickle
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[4]  # experiments -> archive -> production -> scripts -> repo
sys.path.insert(0, str(ROOT))

from scripts.production.config import FEATURES_ALL, HORIZON
from scripts.production.generate_signal import (
    train_regression_ensemble, train_classifier_ensemble,
    last_retrain_date, _config_fingerprint,
)

DATA_DIR = ROOT / 'scripts' / 'production' / 'data'


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--cutoff', default=None,
                    help='YYYY-MM-DD; treina com date <= cutoff (default: ultimo retrain agendado)')
    ap.add_argument('--seed', type=int, default=242)
    args = ap.parse_args()

    ds = pd.read_csv(DATA_DIR / 'dataset_production.csv', parse_dates=['date'])
    ds = ds.sort_values('date').reset_index(drop=True)
    today = ds['date'].iloc[-1].date()

    cutoff = pd.Timestamp(args.cutoff) if args.cutoff else pd.Timestamp(last_retrain_date(today))
    print(f"Last close in dataset: {today}")
    print(f"Cutoff for aligned retrain: {cutoff.date()} (train on date <= cutoff)")

    sub = ds[ds['date'] <= cutoff].reset_index(drop=True)
    n = len(sub)
    if sub['date'].iloc[-1] != cutoff:
        print(f"WARN: cutoff not in dataset; last date used: {sub['date'].iloc[-1].date()}")

    prices = sub['price_usd'].values
    X = np.nan_to_num(sub[FEATURES_ALL].values.astype(float), nan=0.0)

    target_reg = np.zeros(n)
    target_cls = np.zeros(n)
    for i in range(n - HORIZON):
        target_reg[i] = (prices[i + HORIZON] - prices[i]) / prices[i]
        target_cls[i] = 1.0 if prices[i + HORIZON] > prices[i] else 0.0

    # identical to generate_signal.py: gap, index range, NaN filter
    gap = max(HORIZON, 5)
    train_end = n - gap
    train_idx = np.arange(60, train_end + 1)
    train_idx = train_idx[~np.any(np.isnan(X[train_idx]), axis=1)]
    print(f"Valid training samples: {len(train_idx)} | features: {len(FEATURES_ALL)}")

    print("Training regressor ensemble...")
    reg_models = train_regression_ensemble(X[train_idx], target_reg[train_idx], args.seed)
    print("Training classifier ensemble...")
    cls_models = train_classifier_ensemble(X[train_idx], target_cls[train_idx], args.seed)

    out_path = DATA_DIR / 'cached_models.pkl'
    with open(out_path, 'wb') as f:
        pickle.dump({
            'reg_models': reg_models,
            'cls_models': cls_models,
            'train_end': train_end,
            'trained_date': cutoff.strftime('%Y-%m-%d'),
            'seed': args.seed,
            'version': 'E1-D7-H1',
            'config_fp': _config_fingerprint(),
            'aligned_to_schedule': True,
        }, f)
    print(f"\nCache saved: {out_path}")
    print(f"  trained_date={cutoff.date()}, train_end={train_end}, fp={_config_fingerprint()}")


if __name__ == '__main__':
    main()
