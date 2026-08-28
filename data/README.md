# DATA - Data Sources (raw inputs)

**Last Updated:** 2026-06-09

> **STATUS / LINEAGE:** this directory holds **raw source CSVs** and documents the
> **legacy** pipeline (`build_dataset.py`, ~280 features, manual export from Artemis). The
> canonical **PRODUCTION pipeline** is a different one and lives in `scripts/production/`:
> `fetch_raw_data.py` -> `bootstrap_from_original.py` -> `dataset_production.csv`
> (**32 features**, E1 D7 + H1). See
> [`scripts/production/INSTRUCTIONS.md`](../scripts/production/INSTRUCTIONS.md) and
> [`docs/ARCHITECTURE_UX.md`](../docs/ARCHITECTURE_UX.md). The tables below describe the
> columns of the raw sources and remain useful as a reference for the data sources.

---

## OVERVIEW

```
data/
├── bitcoin_all_data.csv    # Artemis - On-chain, Futures, Dev Activity
├── btc.csv                  # CoinMetrics - MVRV, Hash Rate, Flows
├── binance_data.csv         # Binance API - OHLCV, Funding, Basis
├── onchain_data.csv         # Blockchain.com + BGeometrics - Mempool, SOPR, NUPL
├── fred_cache.csv           # FRED API - Macro (local cache)
└── README.md                # This file
```

---

## 1. bitcoin_all_data.csv (Artemis)

### Source
- **Provider:** Artemis Terminal (https://app.artemis.xyz)
- **How to obtain:** Manual export from the Artemis dashboard
- **Frequency:** Daily

### Columns Used (32 of 47)
| Original Column | Pipeline Column | Description |
|-----------------|-------------------|-----------|
| `asset_price_close` | `price_usd` | Closing price |
| `asset_price_open/high/low` | `price_open/high/low` | OHLC (replaced by Binance) |
| `asset_price_volume` | `volume_usd` | Volume in USD |
| `asset_sharpe-ratio_*` | `sharpe_1y/3y/30d/90d_artemis` | Pre-computed Sharpe Ratios |
| `asset_volatility_*` | `volatility_1y/3y_artemis` | Pre-computed volatility |
| `asset_futures-funding-rate_*` | `funding_rate`, `funding_rate_volume` | Funding rate |
| `asset_futures-open-interest_*` | `open_interest` | Open Interest |
| `asset_futures-volume_*` | `futures_volume`, `futures_buy/sell_volume` | Futures volume |
| `asset_marketcap_*` | `btc_dominance`, `fdv` | Market Cap, Dominance |
| `network_activity_*` | `active_addresses_24h` | Active addresses |
| `network_ecosystem_*` | `core_commits`, `active_developers`, `ecosystem_commits` | Dev Activity |
| `network_financial_*` | `fees_7d_avg`, `fee_median_usd`, `fees_total_24h`, `network_revenue_24h`, `network_expenses_24h`, `block_rewards_24h` | Fees and Revenue |

### How to Update
1. Go to https://app.artemis.xyz
2. Go to Bitcoin > All Metrics
3. Export a CSV with all metrics
4. Save as `bitcoin_all_data.csv` (the name may include a timestamp)

### Pipeline Handling
```python
# build_dataset.py does the following:
artemis_cols = {
    'asset_price_close': 'price_usd',
    'asset_price_open': 'price_open',  # Replaced by Binance
    ...
}
```

---

## 2. btc.csv (CoinMetrics)

### Source
- **Provider:** CoinMetrics Community API
- **How to obtain:** Download from the site or via API
- **URL:** https://coinmetrics.io/community-network-data/

### Main Columns
| Original Column | Pipeline Column | Description |
|-----------------|-------------------|-----------|
| `time` | `date` | Date |
| `CapMVRVCur` | `mvrv_ratio` | MVRV Ratio (Market Value / Realized Value) |
| `CapMrktCurUSD` | `market_cap` | Market Cap in USD |
| `HashRate` | `hash_rate` | Network hash rate |
| `AdrActCnt` | `active_addresses` | Active addresses |
| `AdrBalCnt` | `addresses_with_balance` | Addresses with balance |
| `BlkCnt` | `block_count` | Blocks mined |
| `IssTotNtv` | `btc_issued_daily` | BTC issued on the day |
| `IssTotUSD` | `issuance_usd` | Issuance value in USD |
| `TxCnt` | `tx_count` | Number of transactions |
| `TxTfrCnt` | `transfer_count` | Number of transfers |
| `FeeTotNtv` | `fees_btc` | Fees paid in BTC |
| `FlowInExNtv` | `exchange_inflow_btc` | BTC flowing into exchanges |
| `FlowOutExNtv` | `exchange_outflow_btc` | BTC flowing out of exchanges |
| `SplyExNtv` | `supply_on_exchanges` | Supply on exchanges |
| `SplyCur` | `circulating_supply` | Circulating supply |

### How to Update
1. Go to https://coinmetrics.io/community-network-data/
2. Download the Bitcoin CSV
3. Save as `btc.csv`

**OR via API:**
```python
import requests
url = "https://community-api.coinmetrics.io/v4/timeseries/asset-metrics"
params = {
    "assets": "btc",
    "metrics": "CapMVRVCur,HashRate,AdrActCnt,...",
    "start_time": "2019-01-01"
}
response = requests.get(url, params=params)
```

---

## 3. binance_data.csv (Binance API)

### Source
- **Provider:** Binance REST API (free)
- **How to obtain:** Run `scripts/data/fetch_binance_data.py`
- **Frequency:** Daily

### Main Columns

#### OHLCV Spot
| Column | Description |
|--------|-----------|
| `spot_open` | Opening price |
| `spot_high` | Daily high price |
| `spot_low` | Daily low price |
| `spot_close` | Closing price |
| `spot_volume_btc` | Volume in BTC |
| `spot_volume_usd` | Volume in USD |
| `spot_trade_count` | Number of trades |
| `spot_taker_buy_btc` | Taker buy volume |
| `spot_taker_buy_ratio` | % buy volume |

#### Futures
| Column | Description |
|--------|-----------|
| `futures_open/high/low/close` | Perpetual futures OHLC |
| `futures_volume_btc/usd` | Futures volume |
| `basis_pct` | Futures premium vs spot (%) |
| `basis_annualized` | Annualized basis |
| `binance_funding_daily` | Sum of the day's funding rates |

#### Derived
| Column | Description |
|--------|-----------|
| `true_range` | True Range (ATR base) |
| `atr_14` | 14-day Average True Range |
| `atr_pct` | ATR as % of price |
| `gap_pct` | Gap between open and previous close |
| `candle_body_ratio` | Body size vs range |
| `has_futures_data` | Flag: has futures data (0/1) |
| `has_funding_data` | Flag: has funding data (0/1) |

### How to Update
```bash
cd C:\Users\you\Documents\longbiased
python scripts/data/fetch_binance_data.py
```

The script:
1. Fetches BTCUSDT spot data since 2017
2. Fetches BTCUSDT futures data since 2019
3. Fetches funding rates since 2020
4. Computes derived features (ATR, candle patterns, basis)
5. Removes features with history < 365 days
6. Saves to `data/binance_data.csv`

### Endpoints Used
```
GET /api/v3/klines           # Spot OHLCV
GET /fapi/v1/klines          # Futures OHLCV
GET /fapi/v1/fundingRate     # Funding rates
```

### Limitations
- L/S Ratios: Only ~30 days of history (removed automatically)
- Historical Open Interest: Limited (removed automatically)

---

## 4. onchain_data.csv (Blockchain.com + BGeometrics)

### Source
- **Blockchain.com API:** Free, no rate limit
- **BGeometrics API:** Free, rate limited (~10 req/hour)
- **How to obtain:** Run `scripts/data/fetch_onchain_data.py`

### Columns
| Column | Source | Description |
|--------|-------|-----------|
| `mempool_tx_count` | Blockchain.com | Transactions in the mempool |
| `mempool_size_bytes` | Blockchain.com | Mempool size |
| `miners_revenue_usd` | Blockchain.com | Miners' revenue |
| `cost_per_tx_usd` | Blockchain.com | Cost per transaction |
| `total_fees_usd` | Blockchain.com | Total fees |
| `n_transactions` | Blockchain.com | Number of transactions |
| `sopr` | BGeometrics | Spent Output Profit Ratio |
| `nupl` | BGeometrics | Net Unrealized Profit/Loss |
| `sth_sopr` | BGeometrics | Short-Term Holder SOPR |
| `realized_price` | BGeometrics | Average purchase price |

### How to Update
```bash
# Fetch everything (may hit the BGeometrics rate limit)
python scripts/data/fetch_onchain_data.py

# Blockchain.com only (always works)
python scripts/data/fetch_onchain_data.py --skip-bgeometrics --skip-google

# BGeometrics only (wait 1h if rate limited)
python scripts/data/fetch_onchain_data.py --only-bgeometrics
```

### Why these metrics matter
- **SOPR < 1:** Holders selling at a loss (capitulation = buy signal)
- **NUPL < 0:** Market in unrealized loss (bottom)
- **NUPL > 0.75:** Euphoria (top)
- **High mempool:** Congested network (high demand)

---

## 5. fred_cache.csv (FRED API)

### Source
- **Provider:** Federal Reserve Economic Data (FRED)
- **How to obtain:** Automatic via `fredapi` (requires an API key)
- **Frequency:** Daily/Weekly

### Columns
| FRED Series | Pipeline Column | Description |
|------------|-------------------|-----------|
| `T10Y2Y` | `yield_curve_2s10s` | Yield Curve (10Y - 2Y) |
| `BAMLH0A0HYM2` | `high_yield_spread` | High Yield Spread |
| `T10YIE` | `breakeven_10y` | Breakeven Inflation 10Y |
| `WALCL` | `fed_balance_sheet` | Fed Balance Sheet |
| `WM2NS` | `m2_supply` | M2 Money Supply |

### How to Get an API Key
1. Sign up at https://fred.stlouisfed.org/
2. Go to My Account > API Keys
3. Create a new API key
4. Add it to `.env`:
```
FRED_API_KEY=your_api_key_here
```

### How to Update
The pipeline updates automatically via the API.
If it fails, it falls back to the local cache (`fred_cache.csv`).

---

## 5. Data Fetched Automatically by the Pipeline

Besides the CSVs, the pipeline fetches data from APIs automatically:

### yfinance (Free)
| Ticker | Column | Description |
|--------|--------|-----------|
| `^VIX` | `vix` | Volatility Index |
| `^GSPC` | `sp500` | S&P 500 |
| `GC=F` | `gold` | Gold |
| `CL=F` | `oil` | Oil |
| `HG=F` | `copper` | Copper |
| `DX-Y.NYB` | `dxy` | Dollar Index |
| `^TNX` | `us10y` | Treasury 10Y |
| `ETH-USD` | `eth` | Ethereum |

### Fear & Greed Index (Free)
```
API: https://api.alternative.me/fng/?limit=0
Column: fear_greed (0-100)
```

### DefiLlama Stablecoins (Free)
```
API: https://stablecoins.llama.fi/stablecoincharts/all
Column: stablecoin_supply
```

---

## PIPELINE FLOW

```
┌─────────────────┐
│ bitcoin_all_data│ ──┐
│     (Artemis)   │   │
└─────────────────┘   │
                      │
┌─────────────────┐   │    ┌───────────────┐    ┌─────────────────┐
│     btc.csv     │ ──┼───>│ build_dataset │───>│ dataset_final   │
│  (CoinMetrics)  │   │    │     .py       │    │     .csv        │
└─────────────────┘   │    └───────────────┘    └─────────────────┘
                      │            │
┌─────────────────┐   │            v
│ binance_data.csv│ ──┤    ┌───────────────┐
│    (Binance)    │   │    │add_extra_     │
└─────────────────┘   │    │features.py    │
                      │    └───────────────┘
┌─────────────────┐   │            │
│  fred_cache.csv │ ──┤            v
│     (FRED)      │   │    Extra features:
└─────────────────┘   │    - Stock-to-Flow
                      │    - Puell Multiple
┌─────────────────┐   │    - Difficulty Ribbon
│   yfinance API  │ ──┤    - Stablecoins
│   (automatic)   │   │
└─────────────────┘   │
                      │
┌─────────────────┐   │
│Fear & Greed API │ ──┘
│   (automatic)   │
└─────────────────┘
```

---

## HOW TO RUN THE PIPELINE

### Prerequisites
```bash
pip install pandas numpy yfinance fredapi requests python-dotenv
```

### Configure .env
```
FRED_API_KEY=your_api_key_here
```

### Update Binance Data (optional, already included)
```bash
python scripts/data/fetch_binance_data.py
```

### Run the Full Pipeline
```bash
python scripts/data/build_dataset.py
```

### Output
- `outputs/dataset.csv` - Final dataset ready for ML

---

## BEST PRACTICES

### 1. Do not use future data (Data Leakage)
The pipeline was fixed to avoid data leakage:
- Rolling statistics use `center=False` (past data only)
- Outlier treatment uses rolling mean/std (not global)
- Imputation uses rolling median (not global)

### 2. Check quality before training
```python
import pandas as pd
df = pd.read_csv('outputs/dataset.csv')

# Check nulls
print(df.isnull().sum().sum())  # Must be 0

# Check date range
print(df['date'].min(), df['date'].max())

# Check target
print(df['target_direction_1d'].value_counts(normalize=True))
```

### 3. Update data regularly
- **Artemis:** Manual download (monthly)
- **CoinMetrics:** Manual download or API (monthly)
- **Binance:** Run the script (automatic)
- **FRED:** Automatic via API
- **yfinance:** Automatic via API

---

## TROUBLESHOOTING

### Error: "No Artemis data file found"
- Check that `bitcoin_all_data*.csv` exists in `data/`
- The file name may include a timestamp (e.g., `bitcoin_all_data_20251204.csv`)

### Error: "CoinMetrics file not found"
- Download the CSV from https://coinmetrics.io/community-network-data/
- Save as `btc.csv`

### Error: "FRED API error"
- Check that `FRED_API_KEY` is set in `.env`
- If it fails, the pipeline uses `fred_cache.csv`

### Outdated Binance data
```bash
python scripts/data/fetch_binance_data.py
```

---

## CHANGELOG

### 2026-01-26 (v2)
- Added SOPR, NUPL, STH-SOPR, Realized Price (BGeometrics API)
- Added mempool, miners revenue (Blockchain.com API)
- Added 8 extra Artemis columns (sharpe 30d/90d, fees, revenue, etc.)
- Final dataset: 256 features, 2530 rows, 0 nulls

### 2026-01-26 (v1)
- Fixed `center=True` -> `center=False` in the regime (avoids data leakage)
- Fixed outlier treatment to use rolling stats
- Fixed imputation to use rolling median
- Created full documentation

### 2026-01-23
- Added Binance as the primary OHLC source
- Removed data prior to Dec 2018
- Renamed `bitcoin_all_data_*.csv` to accept a simple name

### 2026-01-20
- Initial pipeline created
- 186 features in the final dataset
