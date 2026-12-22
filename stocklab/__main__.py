"""python -m stocklab          run everything
python -m stocklab fetch    only download the prices
python -m stocklab report   use the prices that are already downloaded"""
import sys

import numpy as np
import pandas as pd
from sklearn.metrics import roc_auc_score

from . import backtest, fetch, model, store
from .config import INDEX, REPORTS


def report() -> None:
    con = store.main()
    features = con.sql("from features").df()
    labels = con.sql("from labels").df()
    close = con.sql("select ticker, date, close from clean").df().pivot(index="date", columns="ticker", values="close")

    pred = model.walk_forward(features, labels)
    auc = model.score_by_year(pred)

    prices, scores = backtest.tables(pred, features, close)
    results = backtest.run(prices, scores)
    first = backtest.signal_days(len(prices))[0] + 1
    curves = pd.DataFrame({name: money for name, (money, _) in results.items()}, index=prices.index[first:])

    index = con.sql(f"select date, close from prices where ticker = '{INDEX}' and status = 'ok'").df().set_index("date").close
    index = index.reindex(curves.index).ffill()
    curves["vnindex"] = index / index.iloc[0]

    summary = pd.DataFrame({name: backtest.metrics(curves[name].to_numpy()) for name in curves}).T
    summary["sold_each_time"] = pd.Series({name: sold for name, (_, sold) in results.items()})

    luck = backtest.random_portfolios(prices, scores)
    picks = ["logistic", "boosting", "momentum"]  # the strategies that also choose 5 stocks
    summary["better_than_random"] = pd.Series({name: np.mean(luck < summary.yearly_return[name]) for name in picks})

    # The start day is arbitrary, so try all 20 possible ones.
    starts = pd.DataFrame([
        {name: backtest.metrics(money)["yearly_return"] for name, (money, _) in backtest.run(prices, scores, o).items()}
        for o in range(backtest.HOLD_DAYS)])

    # What the same data "promises" when the split is wrong.
    wrong = model.wrong_way(features, labels)
    wrong_scores = wrong.pivot(index="date", columns="ticker", values="score").reindex(index=prices.index, columns=prices.columns)
    wrong_money, _ = backtest.run(prices, {**scores, "wrong": wrong_scores})["wrong"]
    leak = pd.DataFrame([
        {"split": "right: train on the past only", "auc": auc.boosting.iloc[-1], "yearly_return": summary.yearly_return["boosting"]},
        {"split": "wrong: random days", "auc": roc_auc_score(wrong.beats_median, wrong.score),
         "yearly_return": backtest.metrics(wrong_money)["yearly_return"]}]).round(3)

    REPORTS.mkdir(exist_ok=True)
    save = lambda df, name, **kw: df.to_csv(REPORTS / f"{name}.csv", lineterminator="\n", **kw)
    save(con.sql("from quality").df(), "quality", index=False)
    save(auc, "auc", index=False)
    save(leak, "leak", index=False)
    save(summary.round(4).rename_axis("strategy"), "summary")
    save(starts.agg(["min", "median", "max"]).round(4).rename_axis("start_day"), "start_days")
    save(curves.round(4), "curves")
    save(pd.DataFrame({"yearly_return": luck.round(4)}), "random", index=False)
    yearly = curves.groupby(curves.index.year).last()
    yearly = yearly / yearly.shift(fill_value=1) - 1
    save(yearly.round(4).rename_axis("year"), "yearly")

    pd.set_option("display.width", 160)
    for title, df in [("Data quality", con.sql("from quality").df()), ("AUC (0.5 = coin flip)", auc),
                      ("Backtest after costs", summary.round(3)), ("Yearly return for 20 start days", starts.agg(["min", "median", "max"]).round(3)),
                      ("Return in each year", yearly.round(3)), ("Why the split matters", leak)]:
        print(f"\n== {title}\n{df.to_string()}")


if __name__ == "__main__":
    step = sys.argv[1] if len(sys.argv) > 1 else "all"
    if step not in ("all", "fetch", "report"):
        raise SystemExit(__doc__)
    if step in ("all", "fetch"):
        fetch.main()
    if step in ("all", "report"):
        report()
