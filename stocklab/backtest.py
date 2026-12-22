"""Step 4: pretend to trade with the scores, and pay all the costs."""
import numpy as np
import pandas as pd

from .config import FEE, HOLD_DAYS, SELL_TAX, TOP_N


def simulate(prices: np.ndarray, signal_days: list[int], targets: np.ndarray,
             fee: float = FEE, tax: float = SELL_TAX) -> tuple[np.ndarray, float]:
    """Money over time, starting from 1.

    prices       days x stocks, no gaps
    signal_days  row numbers where we decide, after the market closes
    targets      one row per signal: the share of the money in each stock
    We trade at the close of the NEXT day, because the closing price is only known after the close.
    Returns the money for each day and the average share of the portfolio sold at each change.
    """
    first = signal_days[0] + 1
    money = np.ones(len(prices) - first)
    now, held, sold_total = 1.0, np.zeros(prices.shape[1]), 0.0
    for k, day in enumerate(signal_days):
        start = day + 1
        end = signal_days[k + 1] + 1 if k + 1 < len(signal_days) else len(prices) - 1
        target = targets[k]
        bought = np.maximum(target - held, 0).sum()
        sold = np.maximum(held - target, 0).sum()
        now *= 1 - bought * fee - sold * (fee + tax)
        growth = prices[start:end + 1] / prices[start]
        value = growth @ target + (1 - target.sum())  # money that is not invested earns nothing
        money[start - first:end + 1 - first] = now * value
        held = target * growth[-1] / value[-1]
        now *= value[-1]
        sold_total += sold
    return money, sold_total / max(len(signal_days) - 1, 1)


def top_n(scores: np.ndarray, n: int = TOP_N) -> np.ndarray:
    """Put the same amount of money in the n stocks with the best score."""
    out = np.zeros_like(scores)
    ranked = np.where(np.isnan(scores), -np.inf, scores)
    best = np.argsort(-ranked, axis=1, kind="stable")[:, :n]
    np.put_along_axis(out, best, 1 / n, axis=1)
    return out


def metrics(money: np.ndarray) -> dict:
    daily = money[1:] / money[:-1] - 1
    years = len(daily) / 250
    return {
        "total_return": money[-1] - 1,
        "yearly_return": money[-1] ** (1 / years) - 1,
        "yearly_risk": daily.std() * np.sqrt(250),
        "sharpe": daily.mean() / daily.std() * np.sqrt(250),
        "worst_drop": (money / np.maximum.accumulate(money) - 1).min(),
    }


def tables(pred: pd.DataFrame, features: pd.DataFrame, close: pd.DataFrame):
    """Line up prices and scores: same days in the rows, same stocks in the columns."""
    close = close.ffill()
    days = close.index[close.index >= pred.date.min()]
    scores = {name: pred.pivot(index="date", columns="ticker", values=name).reindex(index=days, columns=close.columns)
              for name in ("logistic", "boosting")}
    scores["momentum"] = features.pivot(index="date", columns="ticker", values="ret_120").reindex(
        index=days, columns=close.columns)
    return close.loc[days], scores


def signal_days(n_days: int, offset: int = 0) -> list[int]:
    return list(range(offset, n_days - 1, HOLD_DAYS))


def run(prices: pd.DataFrame, scores: dict, offset: int = 0) -> dict[str, tuple[np.ndarray, float]]:
    values = prices.bfill().to_numpy()  # days before a stock was listed; it cannot be chosen there
    days = signal_days(len(values), offset)
    out = {name: simulate(values, days, top_n(s.to_numpy()[days])) for name, s in scores.items()}
    listed = scores["momentum"].notna().to_numpy()[days].astype(float)
    out["all_stocks"] = simulate(values, days, listed / listed.sum(axis=1, keepdims=True))
    return out


def random_portfolios(prices: pd.DataFrame, scores: dict, n: int = 1000, seed: int = 0) -> np.ndarray:
    """Yearly return of n people who pick 5 random stocks each time. Is the model better than luck?"""
    rng = np.random.default_rng(seed)
    values, days = prices.bfill().to_numpy(), signal_days(len(prices))
    listed = scores["momentum"].notna().to_numpy()[days]
    result = []
    for _ in range(n):
        noise = np.where(listed, rng.random(listed.shape), np.nan)
        result.append(metrics(simulate(values, days, top_n(noise))[0])["yearly_return"])
    return np.array(result)
