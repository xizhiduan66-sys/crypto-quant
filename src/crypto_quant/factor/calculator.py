from __future__ import annotations

from crypto_quant.data.paths import clean_klines_path, features_path
from crypto_quant.data.storage import read_table, write_table
from crypto_quant.factor.definitions import add_factors, add_labels


def build_features(symbol: str, interval: str, horizons: list[int]) -> None:
    df = read_table(clean_klines_path(symbol, interval), parse_dates=["open_time", "close_time"])
    if df.empty:
        raise FileNotFoundError(f"No clean data for {symbol} {interval}")
    out = add_labels(add_factors(df), horizons)
    write_table(out, features_path(symbol, interval))
