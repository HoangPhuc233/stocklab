"""streamlit run dashboard.py : reads only the small CSV files in reports/."""
from pathlib import Path

import altair as alt
import pandas as pd
import streamlit as st

REPORTS = Path(__file__).parent / "reports"
NAMES = {"boosting": "AI model (top 5)", "all_stocks": "All stocks, equal parts", "vnindex": "VN-Index"}
COLORS = ["#257de0", "#f47230", "#00b894"]
INK, MUTED, GRID = "#191919", "#666666", "#e6e6e6"


def load(name: str) -> pd.DataFrame:
    return pd.read_csv(REPORTS / f"{name}.csv")


def show(chart: alt.Chart, height: int, table: pd.DataFrame) -> None:
    chart = (chart.properties(height=height).configure_view(strokeWidth=0)
             .configure_axis(labelColor=MUTED, titleColor=MUTED, gridColor=GRID, domainColor=GRID, tickColor=GRID)
             .configure_legend(labelColor=INK, title=None, orient="top"))
    st.altair_chart(chart, width="stretch", theme=None)
    with st.expander("Show the numbers"):
        st.dataframe(table, hide_index=True, width="stretch")


st.set_page_config(page_title="StockLab", layout="wide")
st.title("StockLab")
curves = load("curves").rename(columns=NAMES)
curves["date"] = pd.to_datetime(curves["date"])
st.caption(f"Can a simple AI model pick Vietnamese stocks? A test on past prices, {curves.date.min():%B %Y} to "
           f"{curves.date.max():%B %Y}, after fees and tax. A learning project, not investment advice.")

summary = load("summary").set_index("strategy")
auc, leak = load("auc"), load("leak")
tiles = st.columns(4)
tiles[0].metric("AI model, per year", f"{summary.yearly_return['boosting']:.1%}")
tiles[1].metric("All stocks, per year", f"{summary.yearly_return['all_stocks']:.1%}")
tiles[2].metric("AI model, worst drop", f"{summary.worst_drop['boosting']:.0%}")
tiles[3].metric("All stocks, worst drop", f"{summary.worst_drop['all_stocks']:.0%}")
st.info(f"The AI model is almost a coin flip (AUC {auc.boosting.iloc[-1]:.2f}, where 0.50 is a coin flip). "
        "It earned about the same as buying all the stocks, but with more risk.")

st.subheader("Growth of 1 VND")
lines = curves.melt("date", list(NAMES.values()), "strategy", "value")
color = alt.Color("strategy:N", scale=alt.Scale(domain=list(NAMES.values()), range=COLORS))
hover = alt.selection_point(on="pointerover", nearest=True, fields=["date"], empty=False)
base = alt.Chart(lines).encode(
    x=alt.X("date:T", title=None, axis=alt.Axis(format="%Y", grid=False, tickCount="year")),
    y=alt.Y("value:Q", title="Value of 1 VND", scale=alt.Scale(zero=False), axis=alt.Axis(tickCount=6)))
wide = alt.Chart(curves).encode(x="date:T").mark_rule(color=MUTED).encode(
    opacity=alt.condition(hover, alt.value(0.6), alt.value(0)),
    tooltip=[alt.Tooltip("date:T", format="%d %b %Y"), *[alt.Tooltip(f"{n}:Q", format=".2f") for n in NAMES.values()]],
).add_params(hover)
show(base.mark_line(strokeWidth=2).encode(color=color) + wide, 340, curves)

left, right = st.columns(2)
with left:
    st.subheader("Return in each year")
    yearly = load("yearly").rename(columns=NAMES)
    bars = yearly.melt("year", list(NAMES.values()), "strategy", "return")
    show(alt.Chart(bars).mark_bar(cornerRadiusEnd=4, stroke="white", strokeWidth=1).encode(
        x=alt.X("year:O", title=None, axis=alt.Axis(labelAngle=0)),
        xOffset=alt.XOffset("strategy:N", sort=list(NAMES.values())),
        y=alt.Y("return:Q", title="Return", axis=alt.Axis(format="%", tickCount=6)), color=color,
        tooltip=["year:O", "strategy:N", alt.Tooltip("return:Q", format=".1%")]), 300, yearly)
with right:
    st.subheader("Better than luck?")
    luck = load("random")
    model = pd.DataFrame({"yearly_return": [summary.yearly_return["boosting"]], "label": ["AI model"]})
    histogram = alt.Chart(luck).mark_bar(color="#a9adb3", cornerRadiusEnd=4).encode(
        x=alt.X("yearly_return:Q", bin=alt.Bin(maxbins=30), title="Yearly return", axis=alt.Axis(format="%", grid=False)),
        y=alt.Y("count()", title="Random portfolios"),
        tooltip=[alt.Tooltip("yearly_return:Q", bin=alt.Bin(maxbins=30), format=".1%", title="Yearly return"),
                 alt.Tooltip("count()", title="Random portfolios")])
    mark = alt.Chart(model).encode(x="yearly_return:Q")
    show(histogram + mark.mark_rule(color=COLORS[0], strokeWidth=2)
         + mark.mark_text(align="left", dx=6, y=8, color=INK).encode(text="label:N"), 300, luck.describe().reset_index())
    st.caption(f"1,000 portfolios of 5 random stocks. The AI model beats {summary.better_than_random['boosting']:.0%} "
               "of them. That is not enough to rule out luck.")

st.subheader("The most common mistake")
st.write(f"If the days are mixed at random before training, the same data promises **{leak.yearly_return[1]:.0%} per year** "
         f"instead of {leak.yearly_return[0]:.0%}. The model has seen days next to the test days, so it already knows "
         "the answer. Real trading would never give this result.")
st.dataframe(leak, hide_index=True, width="stretch")

with st.expander("Data quality checks"):
    st.dataframe(load("quality"), hide_index=True, width="stretch")
