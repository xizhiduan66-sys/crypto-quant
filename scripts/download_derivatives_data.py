from __future__ import annotations

import argparse
import io
import sys
import time
import zipfile
from pathlib import Path

import pandas as pd
import requests

ROOT = Path(__file__).resolve().parents[1]
SRC = ROOT / "src"
if str(SRC) not in sys.path:
    sys.path.insert(0, str(SRC))

from crypto_quant.data.derivatives_paths import raw_funding_rate_path, raw_metrics_path
from crypto_quant.data.storage import write_table

BASE = "https://data.binance.vision/data/futures/um"


def fetch_zip_csv(url: str) -> pd.DataFrame:
    last_error: Exception | None = None
    for attempt in range(3):
        try:
            resp = requests.get(url, timeout=90)
            if resp.status_code == 404:
                return pd.DataFrame()
            resp.raise_for_status()
            break
        except requests.RequestException as exc:
            last_error = exc
            time.sleep(1.5 * (attempt + 1))
    else:
        print(f"skip after retries: {url} error={last_error}")
        return pd.DataFrame()
    with zipfile.ZipFile(io.BytesIO(resp.content)) as zf:
        names = [n for n in zf.namelist() if n.endswith(".csv")]
        if not names:
            return pd.DataFrame()
        with zf.open(names[0]) as f:
            return pd.read_csv(f)


def months_between(start: str, end: str) -> list[str]:
    return [str(p) for p in pd.period_range(pd.Timestamp(start).to_period("M"), pd.Timestamp(end).to_period("M"), freq="M")]


def days_between(start: str, end: str) -> list[str]:
    return [d.strftime("%Y-%m-%d") for d in pd.date_range(pd.Timestamp(start).normalize(), pd.Timestamp(end).normalize(), freq="D")]


def download_funding_rate(symbol: str, start: str, end: str) -> pd.DataFrame:
    frames = []
    for month in months_between(start, end):
        url = f"{BASE}/monthly/fundingRate/{symbol}/{symbol}-fundingRate-{month}.zip"
        df = fetch_zip_csv(url)
        print(f"fundingRate {month}: rows={len(df)}")
        if not df.empty:
            frames.append(df)
    if not frames:
        return pd.DataFrame(columns=["calc_time", "funding_interval_hours", "last_funding_rate"])
    out = pd.concat(frames, ignore_index=True)
    out["calc_time"] = pd.to_numeric(out["calc_time"], errors="coerce")
    start_ms = int(pd.Timestamp(start, tz="UTC").timestamp() * 1000)
    end_ms = int(pd.Timestamp(end, tz="UTC").timestamp() * 1000)
    return out.dropna(subset=["calc_time"]).drop_duplicates("calc_time").sort_values("calc_time").query("@start_ms <= calc_time <= @end_ms")


def download_metrics(symbol: str, start: str, end: str) -> pd.DataFrame:
    frames = []
    for day in days_between(start, end):
        url = f"{BASE}/daily/metrics/{symbol}/{symbol}-metrics-{day}.zip"
        df = fetch_zip_csv(url)
        if not df.empty:
            frames.append(df)
        if day.endswith("-01"):
            print(f"metrics progress day={day} frames={len(frames)}")
    if not frames:
        return pd.DataFrame()
    out = pd.concat(frames, ignore_index=True)
    out["create_time"] = pd.to_datetime(out["create_time"], utc=True, errors="coerce")
    start_ts = pd.Timestamp(start, tz="UTC")
    end_ts = pd.Timestamp(end, tz="UTC")
    return out.dropna(subset=["create_time"]).drop_duplicates("create_time").sort_values("create_time").query("@start_ts <= create_time <= @end_ts")


def main() -> None:
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default="BTCUSDT")
    p.add_argument("--start", default="2021-01-01")
    p.add_argument("--end", default="2026-07-01")
    p.add_argument("--type", choices=["funding", "metrics", "all"], default="all")
    args = p.parse_args()
    if args.type in {"funding", "all"}:
        df = download_funding_rate(args.symbol, args.start, args.end)
        write_table(df, raw_funding_rate_path(args.symbol))
        print(f"stored funding rows={len(df)}")
    if args.type in {"metrics", "all"}:
        df = download_metrics(args.symbol, args.start, args.end)
        write_table(df, raw_metrics_path(args.symbol))
        print(f"stored metrics rows={len(df)}")


if __name__ == "__main__":
    main()
