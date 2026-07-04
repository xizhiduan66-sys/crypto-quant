from __future__ import annotations

import numpy as np
import pandas as pd


def zscore(s: pd.Series, window: int) -> pd.Series:
    mean = s.rolling(window, min_periods=max(5, window // 3)).mean()
    std = s.rolling(window, min_periods=max(5, window // 3)).std()
    return (s - mean) / std.replace(0, np.nan)


def add_factors(df: pd.DataFrame) -> pd.DataFrame:
    out = df.copy().sort_values("open_time")
    out["ret_1"] = out["close"].pct_change()
    for n in [5, 10, 20, 60]:
        out[f"mom_{n}"] = out["close"].pct_change(n)
    for n in [5, 10]:
        out[f"rev_{n}"] = -out[f"mom_{n}"]
    for n in [20, 60]:
        out[f"vol_{n}"] = out["ret_1"].rolling(n, min_periods=max(5, n // 3)).std()
        out[f"ma_gap_{n}"] = out["close"] / out["close"].rolling(n, min_periods=max(5, n // 3)).mean() - 1

    prev_close = out["close"].shift(1)
    true_range = pd.concat(
        [
            out["high"] - out["low"],
            (out["high"] - prev_close).abs(),
            (out["low"] - prev_close).abs(),
        ],
        axis=1,
    ).max(axis=1)
    for n in [14, 20, 60]:
        atr = true_range.rolling(n, min_periods=max(5, n // 3)).mean()
        ma = out["close"].rolling(n, min_periods=max(5, n // 3)).mean()
        out[f"atr_{n}"] = atr
        out[f"close_ma_atr_{n}"] = (out["close"] - ma) / atr.replace(0, np.nan)

    out["volume_z_60"] = zscore(out["volume"], 60)
    out["taker_buy_ratio"] = out["taker_buy_quote_volume"] / out["quote_volume"].replace(0, np.nan)
    out["taker_buy_ratio_z_60"] = zscore(out["taker_buy_ratio"], 60)
    out["range_ratio"] = out["high"] / out["low"] - 1
    out["amplitude_60"] = out["high"].rolling(60, min_periods=20).max() / out["low"].rolling(60, min_periods=20).min() - 1
    return out


def add_labels(df: pd.DataFrame, horizons: list[int]) -> pd.DataFrame:
    out = df.copy()
    for h in horizons:
        out[f"future_ret_{h}"] = out["close"].shift(-h) / out["close"] - 1
    return out
