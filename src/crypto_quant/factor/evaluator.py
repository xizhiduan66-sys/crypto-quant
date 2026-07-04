from __future__ import annotations

import math

import numpy as np
import pandas as pd

from crypto_quant.data.paths import factor_summary_path, features_path
from crypto_quant.data.storage import read_table, write_table


def _safe_corr(a: pd.Series, b: pd.Series, method: str) -> float:
    frame = pd.concat([a, b], axis=1).dropna()
    if len(frame) < 20 or frame.iloc[:, 0].nunique() < 2 or frame.iloc[:, 1].nunique() < 2:
        return float("nan")
    
    if method == "spearman":
        return float(frame.iloc[:, 0].rank().corr(frame.iloc[:, 1].rank(), method="pearson"))
    return float(frame.iloc[:, 0].corr(frame.iloc[:, 1], method="pearson"))


def evaluate_factors(symbol: str, interval: str, factors: list[str], horizons: list[int]) -> pd.DataFrame:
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
            valid = df[["open_time", factor, label]].dropna()
            monthly = valid.set_index("open_time").groupby(pd.Grouper(freq="ME")).apply(
                lambda x: _safe_corr(x[factor], x[label], "spearman")
            ).dropna()
            q = pd.qcut(valid[factor].rank(method="first"), 5, labels=False, duplicates="drop") if len(valid) else pd.Series(dtype=float)
            qret = valid.groupby(q, observed=True)[label].mean() if len(valid) else pd.Series(dtype=float)
            ic_mean = float(monthly.mean()) if len(monthly) else float("nan")
            ic_std = float(monthly.std(ddof=1)) if len(monthly) > 1 else float("nan")
            rows.append({
                "factor": factor,
                "interval": interval,
                "horizon": h,
                "pearson_ic": _safe_corr(valid[factor], valid[label], "pearson"),
                "spearman_ic": _safe_corr(valid[factor], valid[label], "spearman"),
                "monthly_ic_mean": ic_mean,
                "monthly_ic_std": ic_std,
                "icir": ic_mean / ic_std if ic_std and not math.isnan(ic_std) else float("nan"),
                "positive_month_ratio": float((monthly > 0).mean()) if len(monthly) else float("nan"),
                "q_low_return": float(qret.iloc[0]) if len(qret) else float("nan"),
                "q_high_return": float(qret.iloc[-1]) if len(qret) else float("nan"),
                "q_high_minus_low": float(qret.iloc[-1] - qret.iloc[0]) if len(qret) > 1 else float("nan"),
                "sample_size": int(len(valid)),
            })
    out = pd.DataFrame(rows).sort_values(["icir", "spearman_ic"], ascending=False, na_position="last") if rows else pd.DataFrame()
    write_table(out, factor_summary_path(symbol, interval))
    return out
