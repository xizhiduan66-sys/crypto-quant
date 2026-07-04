from __future__ import annotations

from datetime import datetime, timezone

import pandas as pd


def to_utc_ts(value) -> pd.Timestamp:
    ts = pd.Timestamp(value)
    if ts.tzinfo is None:
        ts = ts.tz_localize("UTC")
    return ts.tz_convert("UTC")


def to_ms(value) -> int:
    return int(to_utc_ts(value).timestamp() * 1000)


def now_utc() -> pd.Timestamp:
    return pd.Timestamp(datetime.now(timezone.utc))


def interval_to_ms(interval: str) -> int:
    unit = interval[-1]
    amount = int(interval[:-1])
    scale = {"m": 60_000, "h": 3_600_000, "d": 86_400_000}
    if unit not in scale:
        raise ValueError(f"Unsupported interval: {interval}")
    return amount * scale[unit]


def periods_per_year(interval: str) -> int:
    return int(365 * 24 * 60 * 60 * 1000 / interval_to_ms(interval))
