from __future__ import annotations

import argparse
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.data.paths import clean_klines_path
from crypto_quant.data.storage import read_table, write_table

SUM_COLUMNS = ["volume", "quote_volume", "trade_count", "taker_buy_volume", "taker_buy_quote_volume", "taker_sell_volume", "taker_sell_quote_volume"]


def build_from_1d(symbol: str, target_interval: str, days: int) -> pd.DataFrame:
    daily = read_table(clean_klines_path(symbol, "1d"), parse_dates=["open_time", "close_time"])
    if daily.empty:
        raise FileNotFoundError("Clean 1d data is required before resampling.")
    daily = daily.sort_values("open_time").reset_index(drop=True)
    daily["group"] = np.arange(len(daily)) // days
    sizes = daily.groupby("group").size()
    complete_groups = sizes[sizes == days].index
    daily = daily[daily["group"].isin(complete_groups)]

    rows = []
    for _, g in daily.groupby("group", sort=True):
        row = {
            "open_time": g["open_time"].iloc[0],
            "close_time": g["close_time"].iloc[-1],
            "exchange": "binance",
            "market": "futures_um",
            "symbol": symbol,
            "interval": target_interval,
            "open": g["open"].iloc[0],
            "high": g["high"].max(),
            "low": g["low"].min(),
            "close": g["close"].iloc[-1],
        }
        for col in SUM_COLUMNS:
            row[col] = g[col].sum()
        rows.append(row)
    out = pd.DataFrame(rows)
    write_table(out, clean_klines_path(symbol, target_interval))
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--interval", choices=["3d", "7d"], required=True)
    args = p.parse_args()
    days = int(args.interval[:-1])
    out = build_from_1d(args.symbol, args.interval, days)
    print(f"Built {args.interval} from 1d: {len(out)} rows")


if __name__ == "__main__":
    main()
