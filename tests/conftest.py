import duckdb
import numpy as np
import pandas as pd
import pytest

from stocklab import store


def make_prices(days: int = 700, stocks: int = 8, seed: int = 1) -> pd.DataFrame:
    """Invented prices, so the tests need no internet."""
    rng = np.random.default_rng(seed)
    dates = pd.bdate_range("2018-01-01", periods=days)
    frames = []
    for i in range(stocks):
        close = 20 * np.exp(np.cumsum(rng.normal(0, 0.015, days)))
        frames.append(pd.DataFrame({
            "ticker": f"S{i}", "date": dates, "open": close, "high": close * 1.01, "low": close * 0.99,
            "close": close, "volume": rng.integers(1_000, 9_000, days)}))
    return pd.concat(frames, ignore_index=True)


def build(prices: pd.DataFrame) -> duckdb.DuckDBPyConnection:
    con = duckdb.connect()
    store.build(prices, con)
    return con


@pytest.fixture(scope="session")
def prices():
    return make_prices()


@pytest.fixture(scope="session")
def con(prices):
    return build(prices)
