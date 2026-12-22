import numpy as np
import pandas as pd
import pytest

from stocklab import backtest, model


def test_simulate_by_hand():
    # Decide on day 0, buy at 10 on day 1, the price is 12 at the end: +20%.
    prices = np.array([[5.0], [10.0], [11.0], [12.0]])
    money, _ = backtest.simulate(prices, [0], np.array([[1.0]]), fee=0, tax=0)
    assert money == pytest.approx([1.0, 1.1, 1.2])


def test_jump_before_we_can_trade_is_not_earned():
    # The price doubles between the decision and the trade. Nobody can earn that.
    prices = np.array([[5.0], [10.0], [10.0]])
    money, _ = backtest.simulate(prices, [0], np.array([[1.0]]), fee=0, tax=0)
    assert money[-1] == pytest.approx(1.0)


def test_costs_are_paid_on_every_change():
    # Flat prices, and all the money moves from stock A to stock B once.
    prices = np.ones((5, 2))
    money, sold = backtest.simulate(prices, [0, 2], np.array([[1.0, 0], [0, 1.0]]), fee=0.01, tax=0.02)
    assert money[-1] == pytest.approx(0.99 * (1 - 0.01 - 0.03))
    assert sold == pytest.approx(1.0)


def test_top_n_ignores_stocks_without_a_score():
    weights = backtest.top_n(np.array([[0.9, np.nan, 0.5, 0.7]]), n=2)
    assert weights.tolist() == [[0.5, 0, 0, 0.5]]


def test_worst_drop():
    assert backtest.metrics(np.array([1, 2, 1, 1.5]))["worst_drop"] == pytest.approx(-0.5)


def test_training_rows_have_answers_known_before_the_test_year(con):
    data = con.sql("from labels").df()
    train = model.training_rows(data, 2020)
    assert train.known_on.max() < pd.Timestamp(2020, 1, 1)
    # Rows from late December are left out, because their answer comes in January.
    assert train.date.max() < pd.Timestamp(2019, 12, 5)


def test_model_finds_nothing_in_random_prices(con):
    """The prices are pure luck, so a good score here would mean that the test is broken."""
    pred = model.walk_forward(con.sql("from features").df(), con.sql("from labels").df(), start=2020)
    auc = model.score_by_year(pred).iloc[-1]
    assert abs(auc.logistic - 0.5) < 0.1 and abs(auc.boosting - 0.5) < 0.1
