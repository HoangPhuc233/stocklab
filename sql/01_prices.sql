-- One row per stock and day. Bad rows are not deleted in silence: "status" says what is wrong.
create or replace table prices as
with numbered as (
    select *, row_number() over (partition by ticker, date order by volume desc) as copy
    from raw
)
select
    ticker, date, open, high, low, close, volume,
    case
        when copy > 1 then 'duplicate'
        when close is null or close <= 0 then 'no_price'
        when high < low or close > high * 1.001 or close < low * 0.999 then 'outside_range'
        when volume is null or volume <= 0 then 'no_trade'
        else 'ok'
    end as status
from numbered;

-- Rows used by the next steps. A day without trades still has a valid last price.
create or replace view clean as
select * from prices where status in ('ok', 'no_trade') and ticker <> 'VNINDEX';
