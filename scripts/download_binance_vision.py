from __future__ import annotations

import argparse
import io
import sys
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.data.downloader import RAW_COLUMNS
from crypto_quant.data.paths import raw_klines_path
from crypto_quant.data.storage import read_table, write_table

BASE = "https://data.binance.vision/data/futures/um"


def fetch_zip_csv(url: str) -> pd.DataFrame:
    resp = requests.get(url, timeout=90)
    if resp.status_code == 404:
        return pd.DataFrame(columns=RAW_COLUMNS)
    resp.raise_for_status()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = [n for n in zf.namelist() if n.endswith(".csv")]
        if not names:
            return pd.DataFrame(columns=RAW_COLUMNS)
        with zf.open(names[0]) as f:
            df = pd.read_csv(f, header=None)
    if df.empty:
        return pd.DataFrame(columns=RAW_COLUMNS)
    df = df.iloc[:, :12]
    df.columns = RAW_COLUMNS
    df["open_time_ms"] = pd.to_numeric(df["open_time_ms"], errors="coerce")
    df = df.dropna(subset=["open_time_ms"])
    return df


def months_between(start: str, end: str) -> list[str]:
    periods = pd.period_range(pd.Timestamp(start).to_period("M"), pd.Timestamp(end).to_period("M"), freq="M")
    return [str(p) for p in periods]


def days_between(start: str, end: str) -> list[str]:
    days = pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize(), freq="D")
    return [d.strftime("%Y-%m-%d") for d in days]


def monthly_url(symbol: str, interval: str, month: str) -> str:
    return f"{BASE}/monthly/klines/{symbol}/{interval}/{symbol}-{interval}-{month}.zip"


def daily_url(symbol: str, interval: str, day: str) -> str:
    return f"{BASE}/daily/klines/{symbol}/{interval}/{symbol}-{interval}-{day}.zip"


def download_range(symbol: str, interval: str, start: str, end: str) -> pd.DataFrame:
    frames = []
    start_ts = pd.Timestamp(start, tz="UTC")
    end_ts = pd.Timestamp(end, tz="UTC")
    for month in months_between(start, end):
        df = fetch_zip_csv(monthly_url(symbol, interval, month))
        print(f"monthly {symbol} {interval} {month}: rows={len(df)}")
        if not df.empty:
            frames.append(df)
            continue

        # Monthly files for recent months can lag. Fall back to daily files in that month.
        month_start = max(pd.Timestamp(month + "-01", tz="UTC"), start_ts)
        month_end = min((pd.Timestamp(month + "-01", tz="UTC") + pd.offsets.MonthEnd(0)), end_ts)
        daily_frames = []
        for day in days_between(str(month_start.date()), str(month_end.date())):
            ddf = fetch_zip_csv(daily_url(symbol, interval, day))
            if not ddf.empty:
                daily_frames.append(ddf)
        print(f"daily fallback {symbol} {interval} {month}: files={len(daily_frames)}")
        frames.extend(daily_frames)

    if not frames:
        return pd.DataFrame(columns=RAW_COLUMNS)
    out = pd.concat(frames, ignore_index=True)
    out = out.drop_duplicates("open_time_ms").sort_values("open_time_ms")
    out = out[(out["open_time_ms"] >= int(start_ts.timestamp() * 1000)) & (out["open_time_ms"] <= int(end_ts.timestamp() * 1000))]
    return out


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--interval", required=True)
    p.add_argument("--start", default="2021-01-01")
    p.add_argument("--end", default="2026-07-01")
    p.add_argument("--append", action="store_true")
    args = p.parse_args()
    out = download_range(args.symbol, args.interval, args.start, args.end)
    path = raw_klines_path(args.symbol, args.interval)
    if args.append and path.exists():
        existing = read_table(path)
        out = pd.concat([existing, out], ignore_index=True).drop_duplicates("open_time_ms").sort_values("open_time_ms")
    write_table(out, path)
    print(f"stored {len(out)} rows -> {path}")


if __name__ == "__main__":
    main()
