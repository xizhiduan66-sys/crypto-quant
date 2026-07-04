# Crypto Quant BTCUSDT MVP

A local research MVP for BTCUSDT short-interval quantitative research.

Modules:

- Data: download Binance USDT-M futures klines, normalize, validate.
- Factor: manually defined factors, labels, IC/IR evaluation.
- Strategy: threshold strategy, future-guarded backtest, metrics, trade review.
- Frontend: Streamlit + Plotly terminal-style UI.

## Quick Start

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt

python scripts/download_klines.py --interval 1m --start 2024-01-01
python scripts/build_clean_data.py --interval 1m
python scripts/validate_data.py --interval 1m
python scripts/build_factors.py --interval 1m
python scripts/evaluate_factors.py --interval 1m
python scripts/run_backtest.py --interval 1m --factor mom_20
streamlit run frontend/app.py
```

The project stores results under `data/results/`.

## Notes

- Default execution is `t` signal, `t+1` open fill to reduce look-ahead bias.
- Strategy code is blocked from using columns like `future_ret`, `label`, or `target`.
- The first version uses CSV files for maximum portability; paths use `.parquet` only after optional extension.
