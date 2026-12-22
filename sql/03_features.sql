-- What was known about each stock at the end of each day. Every window looks back only.
create or replace table features as
with daily as (
    select ticker, date, close, volume, high,
           close / lag(close) over w - 1 as ret,
           close - lag(close) over w as diff,
           row_number() over w as day_number
    from clean
    window w as (partition by ticker order by date)
),
raw_features as (
    select
        ticker, date, day_number,
        close / lag(close, 5) over w - 1 as ret_5,
        close / lag(close, 20) over w - 1 as ret_20,
        close / lag(close, 60) over w - 1 as ret_60,
        close / lag(close, 120) over w - 1 as ret_120,
        stddev_samp(ret) over (w rows 19 preceding) as vol_20,
        avg(volume) over (w rows 4 preceding) / nullif(avg(volume) over (w rows 59 preceding), 0) as volume_ratio,
        close / max(high) over (w rows 119 preceding) - 1 as from_high,
        avg(close) over (w rows 19 preceding) / avg(close) over (w rows 99 preceding) - 1 as ma_gap,
        sum(greatest(diff, 0)) over (w rows 13 preceding)
            / nullif(sum(abs(diff)) over (w rows 13 preceding), 0) as rsi_14
    from daily
    window w as (partition by ticker order by date)
)
-- The model compares stocks with each other, so each number becomes a rank from 0 to 1 within the day.
select
    ticker, date,
    percent_rank() over (partition by date order by ret_5) as ret_5,
    percent_rank() over (partition by date order by ret_20) as ret_20,
    percent_rank() over (partition by date order by ret_60) as ret_60,
    percent_rank() over (partition by date order by ret_120) as ret_120,
    percent_rank() over (partition by date order by vol_20) as vol_20,
    percent_rank() over (partition by date order by volume_ratio) as volume_ratio,
    percent_rank() over (partition by date order by from_high) as from_high,
    percent_rank() over (partition by date order by ma_gap) as ma_gap,
    percent_rank() over (partition by date order by rsi_14) as rsi_14
from raw_features
where day_number > 120
order by date, ticker;
