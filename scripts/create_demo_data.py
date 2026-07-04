from __future__ import annotations

import argparse
import math
import sys
from pathlib import Path

import numpy as np
import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.data.paths import raw_klines_path
from crypto_quant.data.storage import write_table

RAW_COLUMNS = [
    "open_time_ms", "open", "high", "low", "close", "volume", "close_time_ms",
    "quote_volume", "trade_count", "taker_buy_volume", "taker_buy_quote_volume", "ignore",
]


def interval_minutes(interval: str) -> int:
    if interval.endswith("m"):
        return int(interval[:-1])
    raise ValueError(f"Only minute intervals are supported in demo data: {interval}")


def make_interval(symbol: str, interval: str, days: int, start: str, seed: int) -> None:
    rng = np.random.default_rng(seed + interval_minutes(interval))
    step = interval_minutes(interval)
    count = int(days * 24 * 60 / step)
    base = pd.Timestamp(start, tz="UTC")
    price = 43000.0
    rows = []

    for i in range(count):
        t = base + pd.Timedelta(minutes=i * step)
        wave = 0.00055 * math.sin(i / 38) + 0.00028 * math.sin(i / 144)
        regime = 0.00008 if (i // 1800) % 2 == 0 else -0.00004
        shock = rng.normal(0, 0.00085)
        ret = wave + regime + shock
        open_price = price
        close_price = max(1000.0, open_price * (1 + ret))
        wick = abs(rng.normal(0.00075, 0.00025))
        high = max(open_price, close_price) * (1 + wick)
        low = min(open_price, close_price) * (1 - wick)
        volume = max(1.0, 900 + 260 * math.sin(i / 60) + rng.normal(0, 90)) * step
        taker_ratio = min(0.82, max(0.18, 0.5 + ret * 120 + rng.normal(0, 0.045)))
        quote_volume = volume * (open_price + close_price) / 2
        taker_buy_volume = volume * taker_ratio
        taker_buy_quote = quote_volume * taker_ratio
        trade_count = int(max(20, volume / 2 + rng.normal(0, 30)))
        open_ms = int(t.timestamp() * 1000)
        close_ms = open_ms + step * 60_000 - 1
        rows.append([
            open_ms, open_price, high, low, close_price, volume, close_ms,
            quote_volume, trade_count, taker_buy_volume, taker_buy_quote, 0,
        ])
        price = close_price

    out = pd.DataFrame(rows, columns=RAW_COLUMNS)
    path = raw_klines_path(symbol, interval)
    write_table(out, path)
    print(f"demo raw data: {path} rows={len(out)}")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--intervals", nargs="+", default=["1m", "3m", "5m"])
    p.add_argument("--days", type=int, default=75)
    p.add_argument("--start", default="2024-01-01")
    p.add_argument("--seed", type=int, default=42)
    args = p.parse_args()
    for interval in args.intervals:
        make_interval(args.symbol, interval, args.days, args.start, args.seed)


if __name__ == "__main__":
    main()
