# StockLab

[![CI](https://github.com/HoangPhuc233/stocklab/actions/workflows/ci.yml/badge.svg)](https://github.com/HoangPhuc233/stocklab/actions/workflows/ci.yml)

**Can a simple AI model pick Vietnamese stocks?** StockLab downloads 11 years of daily prices, checks them,
trains a model on the past only, and pretends to trade with it, including fees and tax.

Short answer: **not really**. The project is about getting an honest answer, not a beautiful one.

![Dashboard](docs/dashboard.jpg)

*A learning project, not investment advice.*

## Results

29 large stocks from the Ho Chi Minh City exchange, January 2020 to December 2026. Every 20 trading days the
strategy buys the 5 stocks with the best score. All numbers are after a 0.15% fee per trade and 0.1% tax per sale.

| Strategy | Return per year | Risk per year | Sharpe | Worst drop |
|---|---:|---:|---:|---:|
| Gradient boosting, top 5 | 15.6% | 24.2% | 0.72 | -57% |
| Logistic regression, top 5 | 14.6% | 24.9% | 0.67 | -59% |
| Momentum, top 5 (no AI: the best 120-day return) | 12.2% | 27.5% | 0.56 | -47% |
| **All stocks in equal parts** | 14.2% | 20.6% | **0.75** | **-37%** |
| VN-Index | 7.7% | 20.2% | 0.47 | -40% |

What I read in these numbers:

- **The model is almost a coin flip.** Its AUC is 0.51, and 0.50 means guessing. In 2022 it was clearly worse than guessing (0.45).
- **It earned a little more, but took more risk.** Buying all the stocks has a better Sharpe ratio and a smaller worst drop.
- **It could be luck.** The model beats 89% of 1,000 portfolios of random stocks. That is not strong evidence.
- **The start day matters.** Starting on each of the 20 possible days gives between 3.7% and 19.1% per year (middle: 12.1%).
  Buying all the stocks always gives between 13.4% and 14.8%.

## The most common mistake

I kept one wrong experiment in the code (`wrong_way` in `model.py`), because it shows why the split matters:

| How the data is split | AUC | "Return" per year |
|---|---:|---:|
| Right: train on the past, test on the next year | 0.51 | 15.6% |
| Wrong: mix all the days at random | 0.70 | **83.9%** |

Two days next to each other share almost the same future. With a random split, the model has already seen the answer.

## How it works

```
price API -> CSV -> DuckDB (4 SQL files) -> model -> backtest -> reports/*.csv -> Streamlit
```

| File | What it does |
|---|---|
| `stocklab/fetch.py` | Downloads the prices, 3 stocks at a time, and tries again after an error |
| `sql/01_prices.sql` | Gives each row a status, so bad rows are never deleted in silence |
| `sql/02_quality.sql` | 7 checks: duplicates, missing days, prices outside the day's range, moves above the 7% limit... |
| `sql/03_features.sql` | 9 numbers per stock and day (returns, risk, volume, RSI...) with window functions |
| `sql/04_labels.sql` | The answer to learn: does the stock beat the middle stock in the next 20 days? |
| `stocklab/model.py` | Trains again for each year, with past data only |
| `stocklab/backtest.py` | Trading with costs, random portfolios, risk numbers |
| `dashboard.py` | Streamlit page; reads only `reports/` |

How I tried not to fool myself:

- **No future information in the inputs.** A test changes all the prices after a day and checks that the inputs before it stay the same.
- **A gap between training and test.** Answers take 20 days to be known, so the last weeks of December are not used for training.
- **Trade one day later.** The decision uses today's closing price, so the trade happens at the close of the next day.
- **An old stock list.** I use the VN30 list from early 2019. Today's list only has companies that did well until today.
- **Settings chosen before the results** (`config.py`), and not changed after.

## Run it

Python 3.12. The dashboard works right after cloning, because the small result files are in `reports/`:

```
pip install -r requirements.txt
streamlit run dashboard.py
```

To download new prices and calculate everything again (about one minute):

```
python -m stocklab
python -m pytest
```

With Docker: `docker build -t stocklab . && docker run -p 8501:8501 stocklab`

## Limits

- **ROS is missing.** It was in the VN30, lost almost all its value and was delisted in 2022. The source has no prices for it,
  so all the strategies that buy stocks look a little better than they should.
- I did not find an official file with the 2019 list. News articles confirm the 4 stocks that joined (TCB, HDB, VHM, EIB),
  but I could not check the other names one by one.
- The stock prices are adjusted for dividends, but the VN-Index is not. Part of the difference between them is only that.
- The backtest assumes that every order is filled at the closing price. On days when a stock hits its price limit, this may be impossible.
- The model sees only prices and volume: no company reports and no news.
- 7 years with about 87 portfolio changes is a small sample.

Prices come from the public chart data of VNDIRECT. They are not stored in this repository.
