from __future__ import annotations

import argparse
import sys
from pathlib import Path

import pandas as pd

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.data.derivatives_paths import (
    clean_funding_rate_path,
    clean_open_interest_path,
    raw_funding_rate_path,
    raw_metrics_path,
)
from crypto_quant.data.storage import read_table, write_table


def build_funding(symbol: str) -> pd.DataFrame:
    raw = read_table(raw_funding_rate_path(symbol))
    if raw.empty:
        raise FileNotFoundError("No raw funding rate data")
    out = pd.DataFrame({
        "funding_time": pd.to_datetime(pd.to_numeric(raw["calc_time"], errors="coerce"), unit="ms", utc=True),
        "symbol": symbol,
        "funding_interval_hours": pd.to_numeric(raw["funding_interval_hours"], errors="coerce"),
        "funding_rate": pd.to_numeric(raw["last_funding_rate"], errors="coerce"),
    }).dropna(subset=["funding_time", "funding_rate"])
    out = out.drop_duplicates("funding_time").sort_values("funding_time")
    write_table(out, clean_funding_rate_path(symbol))
    return out


def build_open_interest(symbol: str) -> pd.DataFrame:
    raw = read_table(raw_metrics_path(symbol), parse_dates=["create_time"])
    if raw.empty:
        raise FileNotFoundError("No raw metrics data")
    out = pd.DataFrame({
        "timestamp": pd.to_datetime(raw["create_time"], utc=True),
        "symbol": symbol,
        "open_interest": pd.to_numeric(raw["sum_open_interest"], errors="coerce"),
        "open_interest_value": pd.to_numeric(raw["sum_open_interest_value"], errors="coerce"),
        "top_trader_long_short_ratio": pd.to_numeric(raw["sum_toptrader_long_short_ratio"], errors="coerce"),
        "account_long_short_ratio": pd.to_numeric(raw["count_long_short_ratio"], errors="coerce"),
        "taker_long_short_vol_ratio": pd.to_numeric(raw["sum_taker_long_short_vol_ratio"], errors="coerce"),
    }).dropna(subset=["timestamp", "open_interest"])
    out = out.drop_duplicates("timestamp").sort_values("timestamp")
    write_table(out, clean_open_interest_path(symbol))
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--type", choices=["funding", "open_interest", "all"], default="all")
    args = p.parse_args()
    if args.type in {"funding", "all"}:
        print(f"clean funding rows={len(build_funding(args.symbol))}")
    if args.type in {"open_interest", "all"}:
        print(f"clean open_interest rows={len(build_open_interest(args.symbol))}")


if __name__ == "__main__":
    main()
