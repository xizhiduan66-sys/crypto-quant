from __future__ import annotations

import argparse

from _bootstrap import ROOT  # noqa: F401
from crypto_quant.common.config import load_yaml
from crypto_quant.strategy.backtest import BacktestConfig, run_threshold_backtest


def main() -> None:
    cfg = load_yaml("config/strategy.yaml")
    p = argparse.ArgumentParser()
    p.add_argument("--symbol", default=cfg["strategy"]["symbol"])
    p.add_argument("--interval", default=cfg["strategy"]["interval"])
    p.add_argument("--factor", default=cfg["strategy"]["factor"])
    p.add_argument("--long-threshold", type=float, default=cfg["signal"]["long_threshold"])
    p.add_argument("--short-threshold", type=float, default=cfg["signal"]["short_threshold"])
    p.add_argument("--fee", type=float, default=cfg["cost"]["fee_rate"])
    p.add_argument("--slippage", type=float, default=cfg["cost"]["slippage_rate"])
    p.add_argument("--wear", type=float, default=cfg["cost"]["wear_rate"])
    p.add_argument("--initial-cash", type=float, default=cfg["portfolio"]["initial_cash"])
    p.add_argument("--leverage", type=float, default=cfg["portfolio"]["leverage"])
    p.add_argument("--stop-loss", type=float, default=cfg["risk"]["stop_loss"])
    p.add_argument("--take-profit", type=float, default=cfg["risk"]["take_profit"])
    p.add_argument("--exit-threshold", type=float, default=None, help="Deprecated: set both long/short exit thresholds.")
    p.add_argument("--long-exit-threshold", type=float, default=cfg["signal"].get("long_exit_threshold", cfg["signal"].get("exit_threshold", 0.0)))
    p.add_argument("--short-exit-threshold", type=float, default=cfg["signal"].get("short_exit_threshold", cfg["signal"].get("exit_threshold", 0.0)))
    p.add_argument("--position-size", type=float, default=cfg["portfolio"].get("position_size", 1.0))
    p.add_argument("--signal-mode", choices=["trend_following", "mean_reversion"], default=cfg["signal"].get("signal_mode", "trend_following"))
    p.add_argument("--allow-long", dest="allow_long", action="store_true", default=cfg["signal"].get("allow_long", True))
    p.add_argument("--no-allow-long", dest="allow_long", action="store_false")
    p.add_argument("--allow-short", dest="allow_short", action="store_true", default=cfg["portfolio"].get("allow_short", True))
    p.add_argument("--no-allow-short", dest="allow_short", action="store_false")
    p.add_argument("--confirmation-bars", type=int, default=cfg["signal"].get("confirmation_bars", 1))
    p.add_argument("--cooldown-bars", type=int, default=cfg["signal"].get("cooldown_bars", 0))
    p.add_argument("--max-holding-bars", type=int, default=cfg["risk"].get("max_holding_bars", 60))
    p.add_argument("--start-date", default=cfg.get("backtest", {}).get("start_date"))
    p.add_argument("--end-date", default=cfg.get("backtest", {}).get("end_date"))
    args = p.parse_args()
    if args.exit_threshold is not None:
        args.long_exit_threshold = args.exit_threshold
        args.short_exit_threshold = args.exit_threshold
    bt_cfg = BacktestConfig(
        symbol=args.symbol,
        interval=args.interval,
        factor=args.factor,
        long_threshold=args.long_threshold,
        short_threshold=args.short_threshold,
        long_exit_threshold=args.long_exit_threshold,
        short_exit_threshold=args.short_exit_threshold,
        initial_cash=args.initial_cash,
        leverage=args.leverage,
        max_leverage=cfg["portfolio"]["max_leverage"],
        position_size=args.position_size,
        allow_long=args.allow_long,
        allow_short=args.allow_short,
        signal_mode=args.signal_mode,
        confirmation_bars=args.confirmation_bars,
        cooldown_bars=args.cooldown_bars,
        fee_rate=args.fee,
        slippage_rate=args.slippage,
        wear_rate=args.wear,
        stop_loss=args.stop_loss,
        take_profit=args.take_profit,
        max_holding_bars=args.max_holding_bars,
        signal_lag_bars=cfg["execution"]["signal_lag_bars"],
        start_date=args.start_date,
        end_date=args.end_date,
    )
    run_dir = run_threshold_backtest(bt_cfg)
    print(f"Backtest saved: {run_dir}")


if __name__ == "__main__":
    main()
