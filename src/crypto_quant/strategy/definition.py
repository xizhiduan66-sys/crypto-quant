from __future__ import annotations

from dataclasses import dataclass


@dataclass
class ThresholdStrategy:
    factor: str
    long_threshold: float
    short_threshold: float
    long_exit_threshold: float = 0.0
    short_exit_threshold: float = 0.0
    leverage: float = 1.0
    position_size: float = 1.0
    allow_long: bool = True
    allow_short: bool = True
    signal_mode: str = "trend_following"

    @property
    def used_columns(self) -> list[str]:
        return [self.factor]

    @property
    def exposure(self) -> float:
        return self.leverage * self.position_size

    def entry_direction(self, value: float) -> int:
        if value != value:
            return 0
        if self.signal_mode == "mean_reversion":
            if self.allow_short and value > self.long_threshold:
                return -1
            if self.allow_long and value < self.short_threshold:
                return 1
        else:
            if self.allow_long and value > self.long_threshold:
                return 1
            if self.allow_short and value < self.short_threshold:
                return -1
        return 0

    def should_exit(self, value: float, current_position: float) -> bool:
        if value != value or current_position == 0:
            return False
        if current_position > 0:
            return value <= self.long_exit_threshold if self.signal_mode == "trend_following" else value >= self.long_exit_threshold
        return value >= self.short_exit_threshold if self.signal_mode == "trend_following" else value <= self.short_exit_threshold

    def target_position(self, value: float, current_position: float) -> float:
        if self.should_exit(value, current_position):
            return 0.0
        direction = self.entry_direction(value)
        if direction:
            return direction * self.exposure
        return current_position
