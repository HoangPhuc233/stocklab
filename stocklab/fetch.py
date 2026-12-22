"""Step 1: download daily prices and save one CSV file per stock."""
import time
from concurrent.futures import ThreadPoolExecutor
from datetime import datetime, timezone

import pandas as pd
import requests

from .config import INDEX, RAW, START, TICKERS

URL = "https://dchart-api.vndirect.com.vn/dchart/history"


def parse(payload: dict, ticker: str) -> pd.DataFrame:
    """Turn the API answer (one list per column) into a table."""
    if payload.get("s") != "ok" or not payload.get("t"):
        raise ValueError(f"{ticker}: no data")
    return pd.DataFrame({
        "ticker": ticker,
        "date": pd.to_datetime(payload["t"], unit="s").date,
        "open": payload["o"], "high": payload["h"], "low": payload["l"],
        "close": payload["c"], "volume": payload["v"],
    })


def download(ticker: str, tries: int = 3) -> pd.DataFrame:
    params = {"resolution": "D", "symbol": ticker, "to": int(time.time()),
              "from": int(datetime.fromisoformat(START).replace(tzinfo=timezone.utc).timestamp())}
    for attempt in range(1, tries + 1):
        try:
            r = requests.get(URL, params=params, timeout=30, headers={"User-Agent": "Mozilla/5.0"})
            r.raise_for_status()
            return parse(r.json(), ticker)
        except (requests.RequestException, ValueError):
            if attempt == tries:
                raise
            time.sleep(2 * attempt)


def main() -> None:
    # The whole history is downloaded again each time: after a dividend or a split,
    # the source changes all the old prices, so adding only the new days would mix two scales.
    RAW.mkdir(parents=True, exist_ok=True)
    tickers = [*TICKERS, INDEX]
    with ThreadPoolExecutor(3) as pool:  # only 3 at a time, to be polite to the server
        for ticker, df in zip(tickers, pool.map(download, tickers)):
            df.to_csv(RAW / f"{ticker}.csv", index=False)
            print(f"{ticker}: {len(df)} days, {df.date.iloc[0]} to {df.date.iloc[-1]}")
