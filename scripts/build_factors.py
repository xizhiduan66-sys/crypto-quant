from __future__ import annotations

import argparse

from _bootstrap import ROOT  # noqa: F401
from crypto_quant.common.config import load_yaml
from crypto_quant.factor.calculator import build_features


def main() -> None:
    data_cfg = load_yaml("config/data.yaml")
    factor_cfg = load_yaml("config/factor.yaml")
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default=data_cfg["symbol"])
    p.add_argument("--interval", default="1m")
    args = p.parse_args()
    build_features(args.symbol, args.interval, factor_cfg["horizons"])
    print(f"Built features for {args.symbol} {args.interval}")


if __name__ == "__main__":
    main()
