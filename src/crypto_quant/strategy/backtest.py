from __future__ import annotations

import json
from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path

import pandas as pd
import yaml

from crypto_quant.common.config import project_path
from crypto_quant.data.paths import features_path
from crypto_quant.data.storage import read_table, write_table
from crypto_quant.strategy.definition import ThresholdStrategy
from crypto_quant.strategy.future_guard import FutureGuard
from crypto_quant.strategy.metrics import calculate_metrics


@dataclass
class BacktestConfig:
    symbol: str
    interval: str
    factor: str
    long_threshold: float
    short_threshold: float
    long_exit_threshold: float
    short_exit_threshold: float
    initial_cash: float
    leverage: float
    max_leverage: float
    position_size: float
    allow_long: bool
    allow_short: bool
    signal_mode: str
    confirmation_bars: int
    cooldown_bars: int
    fee_rate: float
    slippage_rate: float
    wear_rate: float
    stop_loss: float
    take_profit: float
    max_holding_bars: int
    signal_lag_bars: int = 1
    start_date: str | None = None
    end_date: str | None = None


def _fill_price(open_price: float, target: float, current: float, slippage: float) -> float:
    buy = target > current
    return open_price * (1 + slippage if buy else 1 - slippage)


def _parse_utc_date(value: str | None) -> pd.Timestamp | None:
    if not value:
        return None
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        return ts.tz_localize("UTC")
    return ts.tz_convert("UTC")


def _validate_config(cfg: BacktestConfig) -> None:
    if cfg.initial_cash <= 0:
        raise ValueError("initial_cash must be positive")
    if cfg.leverage <= 0 or cfg.leverage > cfg.max_leverage:
        raise ValueError("leverage must be positive and not exceed max_leverage")
    if not 0 < cfg.position_size <= 1:
        raise ValueError("position_size must be in (0, 1]")
    if not cfg.allow_long and not cfg.allow_short:
        raise ValueError("at least one side must be enabled")
    if cfg.signal_mode not in {"trend_following", "mean_reversion"}:
        raise ValueError("signal_mode must be trend_following or mean_reversion")
    if cfg.confirmation_bars < 1:
        raise ValueError("confirmation_bars must be at least 1")
    if cfg.cooldown_bars < 0:
        raise ValueError("cooldown_bars must be non-negative")
    if cfg.max_holding_bars < 1:
        raise ValueError("max_holding_bars must be at least 1")
    if any(x < 0 for x in [cfg.fee_rate, cfg.slippage_rate, cfg.wear_rate, cfg.stop_loss, cfg.take_profit]):
        raise ValueError("cost and risk rates must be non-negative")


def run_threshold_backtest(cfg: BacktestConfig) -> Path:
    _validate_config(cfg)
    guard = FutureGuard(cfg.signal_lag_bars)
    guard.validate_config()
    strategy = ThresholdStrategy(
        factor=cfg.factor,
        long_threshold=cfg.long_threshold,
        short_threshold=cfg.short_threshold,
        long_exit_threshold=cfg.long_exit_threshold,
        short_exit_threshold=cfg.short_exit_threshold,
        leverage=cfg.leverage,
        position_size=cfg.position_size,
        allow_long=cfg.allow_long,
        allow_short=cfg.allow_short,
        signal_mode=cfg.signal_mode,
    )
    guard.validate_strategy_columns(strategy.used_columns)

    df = read_table(features_path(cfg.symbol, cfg.interval), parse_dates=["open_time", "close_time"])
    if df.empty:
        raise FileNotFoundError(f"No feature data for {cfg.symbol} {cfg.interval}")
    start_ts = _parse_utc_date(cfg.start_date)
    end_ts = _parse_utc_date(cfg.end_date)
    if start_ts and end_ts and start_ts > end_ts:
        raise ValueError("start_date must be before end_date")
    if start_ts:
        df = df[df["open_time"] >= start_ts]
    if end_ts:
        df = df[df["open_time"] <= end_ts]
    df = df.sort_values("open_time").reset_index(drop=True)
    if cfg.factor not in df.columns:
        raise ValueError(f"Factor column not found: {cfg.factor}")

    equity = cfg.initial_cash
    position = 0.0
    entry_price = None
    entry_time = None
    entry_equity = None
    entry_signal_time = None
    holding = 0
    pending_target = 0.0
    pending_signal_time = None
    trades = []
    equity_rows = []
    trade_id = 1
    cooldown_remaining = 0

    def confirmed_direction(index: int) -> int:
        needed = max(int(cfg.confirmation_bars), 1)
        if index - needed + 1 < 0:
            return 0
        values = df.iloc[index - needed + 1:index + 1][cfg.factor]
        directions = [strategy.entry_direction(float(v)) for v in values]
        first = directions[0]
        return first if first != 0 and all(d == first for d in directions) else 0

    for i in range(len(df) - cfg.signal_lag_bars):
        row = df.iloc[i]
        next_row = df.iloc[i + cfg.signal_lag_bars]
        prev_equity = equity

        value = float(row[cfg.factor])
        if position != 0 and strategy.should_exit(value, position):
            target = 0.0
        elif position == 0 and cooldown_remaining == 0:
            target = confirmed_direction(i) * strategy.exposure
        else:
            target = position
        pending_target = target
        pending_signal_time = row["open_time"]

        # Mark to market at current close before next order execution.
        if position != 0 and entry_price:
            equity = entry_equity * (1 + position * (row["close"] / entry_price - 1))
            holding += 1

        exit_reason = None
        if position != 0 and entry_price:
            if position > 0:
                stop_hit = row["low"] <= entry_price * (1 - cfg.stop_loss)
                take_hit = row["high"] >= entry_price * (1 + cfg.take_profit)
            else:
                stop_hit = row["high"] >= entry_price * (1 + cfg.stop_loss)
                take_hit = row["low"] <= entry_price * (1 - cfg.take_profit)
            if stop_hit:
                pending_target = 0.0
                exit_reason = "stop_loss"
            elif take_hit:
                pending_target = 0.0
                exit_reason = "take_profit"
            elif holding >= cfg.max_holding_bars:
                pending_target = 0.0
                exit_reason = "max_holding_bars"

        if pending_target != position:
            fill = _fill_price(float(next_row["open"]), pending_target, position, cfg.slippage_rate)
            notional = abs((pending_target - position) * equity)
            fee = notional * cfg.fee_rate
            slippage_cost = notional * cfg.slippage_rate
            wear_cost = notional * cfg.wear_rate
            total_cost = fee + wear_cost
            old_position = position

            if old_position != 0 and entry_price is not None:
                gross_pnl = entry_equity * old_position * (fill / entry_price - 1)
                net_pnl = gross_pnl - total_cost
                equity = entry_equity + net_pnl
                trades.append({
                    "trade_id": trade_id,
                    "symbol": cfg.symbol,
                    "side": "long" if old_position > 0 else "short",
                    "signal_time": entry_signal_time,
                    "entry_time": entry_time,
                    "entry_price": entry_price,
                    "exit_time": next_row["open_time"],
                    "exit_price": fill,
                    "leverage": abs(old_position),
                    "gross_pnl": gross_pnl,
                    "fee": fee,
                    "slippage_cost": slippage_cost,
                    "wear_cost": wear_cost,
                    "net_pnl": net_pnl,
                    "return_pct": net_pnl / entry_equity,
                    "holding_bars": holding,
                    "exit_reason": exit_reason or "signal_exit",
                })
                trade_id += 1
                entry_price = entry_time = entry_equity = entry_signal_time = None
                holding = 0
                cooldown_remaining = max(int(cfg.cooldown_bars), 0)

            position = pending_target
            if position != 0:
                equity -= total_cost
                entry_price = fill
                entry_time = next_row["open_time"]
                entry_equity = equity
                entry_signal_time = pending_signal_time
                holding = 0

        if cooldown_remaining > 0 and position == 0:
            cooldown_remaining -= 1

        bar_return = equity / prev_equity - 1 if prev_equity else 0.0
        equity_rows.append({
            "timestamp": row["open_time"],
            "equity": equity,
            "position": position,
            "bar_return": bar_return,
            "factor": row[cfg.factor],
            "close": row["close"],
        })

    eq_df = pd.DataFrame(equity_rows)
    tr_df = pd.DataFrame(trades)
    guard.validate_trades(tr_df)
    metrics = calculate_metrics(eq_df, tr_df, cfg.interval, cfg.initial_cash)

    run_id = datetime.now(timezone.utc).strftime("%Y%m%d_%H%M%S") + f"_{cfg.factor}_{cfg.interval}"
    run_dir = project_path("data", "results", "strategy", "runs", run_id)
    run_dir.mkdir(parents=True, exist_ok=True)
    write_table(eq_df, run_dir / "equity_curve.csv")
    write_table(tr_df, run_dir / "trades.csv")
    with (run_dir / "metrics.json").open("w", encoding="utf-8") as f:
        json.dump(metrics, f, indent=2)
    with (run_dir / "config.yaml").open("w", encoding="utf-8") as f:
        yaml.safe_dump(cfg.__dict__, f, sort_keys=False)
    return run_dir
