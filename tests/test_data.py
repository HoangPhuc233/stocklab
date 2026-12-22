import pandas as pd
import pytest

from conftest import build
from stocklab import fetch


def counts(con) -> dict:
    return dict(con.sql("select check_name, n from quality").fetchall())


def test_clean_data_has_no_problems(con):
    problems = counts(con)
    problems.pop("rows")
    assert set(problems.values()) == {0}


def test_quality_report_finds_planted_errors(prices):
    bad = prices.copy()
    bad.loc[10, "close"] = 0                       # no price
    bad.loc[20, "close"] = bad.loc[20, "high"] * 2  # above the high of the day
    bad.loc[30, "volume"] = 0                      # no trade
    bad = pd.concat([bad.drop(index=40), bad.loc[[50]]], ignore_index=True)  # one day missing, one day twice
    found = counts(build(bad))
    assert (found["no_price"], found["outside_range"], found["no_trade"], found["duplicate"]) == (1, 1, 1, 1)
    assert found["missing_day"] == 3  # the deleted day and the two bad prices


def test_features_never_look_at_the_future(prices, con):
    """Change every price after a day: the features until that day must stay the same."""
    cut = sorted(prices.date.unique())[400]
    changed = prices.copy()
    late = changed.date > cut
    changed.loc[late, ["open", "high", "low", "close"]] *= 3
    query = f"from features where date <= '{pd.Timestamp(cut).date()}' order by ticker, date"
    pd.testing.assert_frame_equal(con.sql(query).df(), build(changed).sql(query).df())


def test_label_is_the_return_from_day_1_to_day_21(prices, con):
    close = prices[prices.ticker == "S0"].close.to_numpy()
    got = con.sql("select future_ret from labels where ticker = 'S0' order by date limit 1").fetchall()[0][0]
    assert got == pytest.approx(close[21] / close[1] - 1)


def test_parse_reads_the_api_answer():
    df = fetch.parse({"s": "ok", "t": [1483401600], "o": [1], "h": [3], "l": [1], "c": [2], "v": [9]}, "FPT")
    assert (str(df.date[0]), df.close[0], df.ticker[0]) == ("2017-01-03", 2, "FPT")
    with pytest.raises(ValueError):
        fetch.parse({"s": "no_data", "t": []}, "ROS")
