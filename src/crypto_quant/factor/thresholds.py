from __future__ import annotations

import math

import pandas as pd

from crypto_quant.data.paths import features_path
from crypto_quant.data.storage import read_table, write_table
from crypto_quant.common.config import project_path

LONG_QUANTILES = [0.70, 0.75, 0.80, 0.85, 0.90, 0.95]
SHORT_QUANTILES = [0.30, 0.25, 0.20, 0.15, 0.10, 0.05]


def factor_threshold_path(symbol: str, interval: str):
    return project_path("data", "results", "factor", f"{symbol}_{interval}_thresholds.csv")


def _score(mean_return: float, std_return: float, sample_count: int, side: str) -> float:
    if sample_count <= 0 or std_return <= 0 or math.isnan(std_return):
        return float("nan")
    directional_mean = mean_return if side == "long" else -mean_return
    return directional_mean / std_return * math.sqrt(sample_count)


def evaluate_thresholds(
    symbol: str,
    interval: str,
    factors: list[str],
    horizons: list[int],
    min_sample_count: int = 100,
) -> pd.DataFrame:
    df = read_table(features_path(symbol, interval), parse_dates=["open_time", "close_time"])
    if df.empty:
        raise FileNotFoundError(f"No features for {symbol} {interval}")

    rows = []
    for factor in factors:
        if factor not in df.columns:
            continue
        for h in horizons:
            label = f"future_ret_{h}"
            if label not in df.columns:
                continue
            valid = df[[factor, label]].dropna()
            if len(valid) < min_sample_count:
                continue

            for side, quantiles in [("long", LONG_QUANTILES), ("short", SHORT_QUANTILES)]:
                for q in quantiles:
                    threshold = float(valid[factor].quantile(q))
                    sample = valid[valid[factor] >= threshold] if side == "long" else valid[valid[factor] <= threshold]
                    if sample.empty:
                        continue
                    returns = sample[label]
                    mean_return = float(returns.mean())
                    std_return = float(returns.std(ddof=1))
                    if side == "long":
                        win_rate = float((returns > 0).mean())
                    else:
                        win_rate = float((returns < 0).mean())
                    rows.append(
                        {
                            "factor": factor,
                            "interval": interval,
                            "horizon": h,
                            "side": side,
                            "quantile": q,
                            "threshold": threshold,
                            "sample_count": int(len(sample)),
                            "mean_return": mean_return,
                            "median_return": float(returns.median()),
                            "win_rate": win_rate,
                            "return_std": std_return,
                            "score": _score(mean_return, std_return, len(sample), side),
                            "recommended": False,
                        }
                    )

    out = pd.DataFrame(rows)
    if not out.empty:
        enough = out[out["sample_count"] >= min_sample_count].copy()
        for (factor, horizon, side), group in enough.groupby(["factor", "horizon", "side"]):
            directional = group[group["score"] > 0]
            if directional.empty:
                continue
            idx = directional["score"].idxmax()
            out.loc[idx, "recommended"] = True
        out = out.sort_values(["factor", "horizon", "side", "recommended", "score"], ascending=[True, True, True, False, False])

    write_table(out, factor_threshold_path(symbol, interval))
    return out
