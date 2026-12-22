-- The answer the model must learn: will this stock do better than the middle stock?
-- This is the only file that looks at the future, and it is never used as an input of the model.
-- We decide after the close of day 0, buy on day 1 and sell 20 trading days later (day 21).
create or replace table labels as
with future as (
    select ticker, date,
           lead(close, 21) over w / lead(close, 1) over w - 1 as future_ret,
           lead(date, 21) over w as known_on
    from clean
    window w as (partition by ticker order by date)
)
select ticker, date, future_ret, known_on,
       (future_ret > median(future_ret) over (partition by date))::int as beats_median
from future
where future_ret is not null;
