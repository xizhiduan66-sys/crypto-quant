from __future__ import annotations

import argparse

from _bootstrap import ROOT  # noqa: F401
from crypto_quant.common.config import load_yaml
from crypto_quant.data.downloader import BinanceKlineDownloader


def main() -> None:
    cfg = load_yaml("config/data.yaml")
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default=cfg["symbol"])
    p.add_argument("--interval", default="1m")
    p.add_argument("--start", default=cfg["start_date"])
    p.add_argument("--end", default=cfg.get("end_date"))
    args = p.parse_args()
    bcfg = cfg["binance"]
    df = BinanceKlineDownloader(bcfg["base_url"], bcfg["klines_path"], bcfg["request_limit"]).download(
        args.symbol, args.interval, args.start, args.end
    )
    print(f"Downloaded/stored {len(df)} raw rows for {args.symbol} {args.interval}")


if __name__ == "__main__":
    main()
