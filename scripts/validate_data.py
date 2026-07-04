from __future__ import annotations

import argparse

from _bootstrap import ROOT  # noqa: F401
from crypto_quant.common.config import load_yaml
from crypto_quant.data.validator import validate_klines


def main() -> None:
    cfg = load_yaml("config/data.yaml")
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default=cfg["symbol"])
    p.add_argument("--interval", default="1m")
    args = p.parse_args()
    print(validate_klines(args.symbol, args.interval).to_string(index=False))


if __name__ == "__main__":
    main()
