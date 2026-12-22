-- A small report that is read before trusting any result.
create or replace table quality as
with days as (select distinct date from clean),
life as (select ticker, min(date) as first_day, max(date) as last_day from clean group by ticker),
missing as (
    select count(*) as n
    from life join days on days.date between life.first_day and life.last_day
    left join clean using (ticker, date)
    where clean.ticker is null
),
moves as (
    select close / lag(close) over (partition by ticker order by date) - 1 as move,
           row_number() over (partition by ticker order by date) as day_number
    from clean
),
stale as (select max(date) - min(last_day) as n from life, days)
select 'rows' as check_name, count(*) as n, 'all rows downloaded' as meaning from prices
union all select 'duplicate', count(*), 'same stock and day twice' from prices where status = 'duplicate'
union all select 'no_price', count(*), 'price is empty or zero' from prices where status = 'no_price'
union all select 'outside_range', count(*), 'close is not between low and high' from prices where status = 'outside_range'
union all select 'no_trade', count(*), 'nobody traded that day (row is kept)' from prices where status = 'no_trade'
union all select 'missing_day', n, 'the market was open but the stock has no row' from missing
union all select 'too_big_move', count(*), 'more than 7.5% in a day; the HOSE limit is 7%' from moves where abs(move) > 0.075 and day_number > 20
union all select 'days_behind', n, 'days between the newest data and the stock updated last' from stale;
