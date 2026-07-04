from __future__ import annotations

import math

import numpy as np
import pandas as pd

from crypto_quant.common.time import periods_per_year


def calculate_metrics(equity: pd.DataFrame, trades: pd.DataFrame, interval: str, initial_cash: float) -> dict:
    if equity.empty:
        return {}
    eq = equity["equity"].astype(float)
    rets = equity["bar_return"].fillna(0).astype(float)
    total_return = eq.iloc[-1] / initial_cash - 1
    days = max((pd.Timestamp(equity["timestamp"].iloc[-1]) - pd.Timestamp(equity["timestamp"].iloc[0])).total_seconds() / 86400, 1 / 24)
    annual_return = (eq.iloc[-1] / initial_cash) ** (365 / days) - 1 if eq.iloc[-1] > 0 else -1
    ppy = periods_per_year(interval)
    sharpe = rets.mean() / rets.std(ddof=1) * math.sqrt(ppy) if rets.std(ddof=1) > 0 else float("nan")
    drawdown = eq / eq.cummax() - 1

    if trades.empty:
        win_rate = pnl_ratio = profit_factor = avg_holding = float("nan")
        total_fee = total_slippage = total_wear = 0.0
    else:
        net = trades["net_pnl"].astype(float)
        wins = net[net > 0]
        losses = net[net < 0]
        win_rate = len(wins) / len(net) if len(net) else float("nan")
        pnl_ratio = wins.mean() / abs(losses.mean()) if len(wins) and len(losses) else float("nan")
        profit_factor = wins.sum() / abs(losses.sum()) if len(losses) else float("nan")
        avg_holding = float(trades["holding_bars"].mean())
        total_fee = float(trades["fee"].sum())
        total_slippage = float(trades["slippage_cost"].sum())
        total_wear = float(trades["wear_cost"].sum())

    monthly = equity.copy()
    monthly["timestamp"] = pd.to_datetime(monthly["timestamp"], utc=True)
    monthly = monthly.set_index("timestamp")["equity"].resample("ME").last().pct_change().dropna()
    return {
        "total_return": float(total_return),
        "annual_return": float(annual_return),
        "monthly_return": float(monthly.mean()) if len(monthly) else float("nan"),
        "sharpe_ratio": float(sharpe),
        "max_drawdown": float(drawdown.min()),
        "win_rate": float(win_rate),
        "profit_loss_ratio": float(pnl_ratio),
        "profit_factor": float(profit_factor),
        "trade_count": int(len(trades)),
        "avg_holding_bars": float(avg_holding),
        "total_fee": total_fee,
        "total_slippage": total_slippage,
        "total_wear": total_wear,
        "total_cost": total_fee + total_slippage + total_wear,
        "final_equity": float(eq.iloc[-1]),
    }
