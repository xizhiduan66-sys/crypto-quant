from __future__ import annotations

FORBIDDEN_TOKENS = ("future_ret", "label", "target", "forward", "next_")


class FutureGuard:
    def __init__(self, signal_lag_bars: int = 1, forbid_label_columns: bool = True):
        self.signal_lag_bars = signal_lag_bars
        self.forbid_label_columns = forbid_label_columns

    def validate_config(self) -> None:
        if self.signal_lag_bars < 1:
            raise ValueError("signal_lag_bars must be >= 1. Use t signal and t+1 execution.")

    def validate_strategy_columns(self, columns: list[str]) -> None:
        if not self.forbid_label_columns:
            return
        bad = [c for c in columns if any(token in c.lower() for token in FORBIDDEN_TOKENS)]
        if bad:
            raise ValueError(f"Strategy attempted to use future/label columns: {bad}")

    def validate_trades(self, trades) -> None:
        if trades is None or len(trades) == 0:
            return
        bad = trades[trades["entry_time"] <= trades["signal_time"]]
        if len(bad):
            raise ValueError("Look-ahead violation: trade entry_time must be after signal_time.")
