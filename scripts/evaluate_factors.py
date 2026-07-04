from __future__ import annotations

import argparse

from _bootstrap import ROOT  # noqa: F401
from crypto_quant.common.config import load_yaml
from crypto_quant.factor.evaluator import evaluate_factors
from crypto_quant.factor.thresholds import evaluate_thresholds
from crypto_quant.factor.registry import enabled_factor_columns


def main() -> None:
    data_cfg = load_yaml("config/data.yaml")
    factor_cfg = load_yaml("config/factor.yaml")
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default=data_cfg["symbol"])
    p.add_argument("--interval", default="1m")
    args = p.parse_args()
    factors = enabled_factor_columns(factor_cfg)
    out = evaluate_factors(args.symbol, args.interval, factors, factor_cfg["horizons"])
    thresholds = evaluate_thresholds(args.symbol, args.interval, factors, factor_cfg["horizons"])
    print(out.head(20).to_string(index=False))
    print(f"Generated threshold rows: {len(thresholds)}")


if __name__ == "__main__":
    main()
