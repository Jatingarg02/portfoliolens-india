"""Optional Streamlit interface. Run with streamlit run app.py."""
import os
from pathlib import Path
import plotly.express as px
import streamlit as st
from analysis import analyse, benchmark
from holdings import fetch_holdings
from risk import statistics, concentration, basket

st.set_page_config(page_title="PortfolioLens India", layout="wide")
st.title("PortfolioLens India")
root = Path(__file__).parent
file = st.sidebar.file_uploader("Holdings", type=["csv", "xlsx"])
history = st.sidebar.file_uploader("Portfolio and Nifty 50 history", type=["csv"])
if st.sidebar.button("Import from Kite"):
    try:
        st.session_state.broker = fetch_holdings()
        st.session_state.pop("batch", None)
    except ValueError as error:
        st.error(str(error))
broker = st.session_state.get("broker")
if broker:
    st.caption("Kite holdings imported " + broker[1] + ". Trade times unknown. " + broker[2])
    if st.sidebar.button("Return to file or sample"):
        st.session_state.pop("broker")
        st.rerun()
elif not file:
    st.info("Illustrative holdings and prices. Add your file in the sidebar.")
try:
    df = broker[0] if broker else analyse(file.getvalue() if file else (root / "sample.csv").read_bytes())
except Exception as error:
    st.error(f"Could not import holdings. {error}")
    st.stop()

from prices import update
import hashlib
identity = "broker" if broker else hashlib.sha256(file.getvalue() if file else b"demo").hexdigest()
if st.session_state.get("identity") != identity:
    st.session_state.identity = identity
    st.session_state.pop("batch", None)
st.sidebar.caption("Kite uses Exchange from your file, default NSE. Only symbols and exchanges are requested.")
if st.sidebar.button("Refresh Kite prices"):
    try:
        st.session_state.batch = update(df)
    except ValueError as error:
        st.error(f"{error} Prices unchanged.")
if "batch" in st.session_state:
    df, checked = st.session_state.batch
    st.caption("Kite checked " + checked + " · Trade or quote times in IST")
    if (df.Source != "Kite").any():
        st.warning("Some timestamps were missing or older than two minutes at refresh.")
    if st.sidebar.button("Restore imported prices"):
        st.session_state.pop("batch")
        st.rerun()

st.caption(f"{(df.Sector != 'Unclassified').sum()} of {len(df)} holdings classified")
value, cost = df.Value.sum(), df.Cost.sum()
for col, title, amount in zip(st.columns(4), ["Current value", "Invested", "Unrealised P&L", "Return"],
                              [f"₹{value:,.2f}", f"₹{cost:,.2f}", f"₹{value-cost:,.2f}", f"{value/cost-1:.2%}"]):
    col.metric(title, amount)
left, right = st.columns(2)
sectors = df.groupby("Sector", as_index=False).Value.sum()
left.plotly_chart(px.pie(sectors, names="Sector", values="Value", hole=.58, title="Sector allocation"))
right.plotly_chart(px.bar(df, x="Symbol", y="WeightPct", title="Position weights (%)"))
st.caption(f"Largest stock {df.WeightPct.max():.1f}% · Top {min(3,len(df))} combined {df.WeightPct.head(3).sum():.1f}% · Snapshot prices only")
st.metric("Concentration score / 100", f"{concentration(df):.1f}")
st.caption("100 times the square root of summed squared portfolio weights. Measures concentration only.")
for group,limit in [("Symbol",15),("Sector",30)]:
    for name,w in df.groupby(group).WeightPct.sum().items():
        if w>=limit:
            st.warning(f"{group} concentration: {name} accounts for {w:.2f}% (threshold {limit}%).")
dimension=st.radio("P&L by",["Symbol","Sector"],horizontal=True)
measure=st.radio("Units",["Gain","ReturnPct"],horizontal=True)
bars=df.groupby(dimension,as_index=False)[["Gain","Cost"]].sum()
bars["ReturnPct"]=100*bars.Gain/bars.Cost
st.plotly_chart(px.bar(bars.sort_values(measure),x=measure,y=dimension,orientation="h",
                       title="Unrealised profit and loss",hover_data=["Cost","Gain","ReturnPct"]))
st.dataframe(df.round(2), hide_index=True)
st.download_button("Download holdings and returns", df.to_csv(index=False).encode("utf-8-sig"), "report.csv")
st.subheader("Nifty 50 comparison")
st.caption("Separate history with no external cash flows. Both series start at 100.")
model=st.button("Model the last year with current quantities")
if model or history or (not file and not broker):
    try:
        levels = basket([{"key":d.Exchange+":"+d.Symbol,"qty":d.Quantity} for d in df.itertuples()]) if model else benchmark(history.getvalue() if history else (root / "history.csv").read_bytes())
        if model:
            st.warning("Hypothetical fixed quantities. Excludes trades and dividends.")
        elif not history:
            st.caption("Illustrative series")
        st.plotly_chart(px.line(levels, y=["Portfolio", "Nifty50"]))
        stats=statistics(levels)
        a,b,c=st.columns(3)
        a.metric("Beta", "N/A" if stats["beta"] is None else f"{stats['beta']:.2f}")
        b.metric("Annualised volatility", "N/A" if stats["volatility"] is None else f"{stats['volatility']:.2%}")
        c.metric("Maximum drawdown",f"{stats['drawdown']:.2%}")
        st.caption("Beta and volatility require 21 daily levels. Beta also needs variable index returns.")
        st.plotly_chart(px.area(100*(levels.Portfolio/levels.Portfolio.cummax()-1), title="Drawdown (%)"))
        last = levels.iloc[-1]
        st.write(f"Difference {last.Portfolio-last.Nifty50:+.2f} percentage points")
    except Exception as error:
        st.error(str(error))

if (file or broker) and os.getenv("PORTFOLIOLENS_DSN") and st.button("Save snapshot to configured PostgreSQL database"):
    import psycopg
    from uuid import uuid4
    snapshot = uuid4()
    with psycopg.connect(os.environ["PORTFOLIOLENS_DSN"]) as conn:
        with conn.cursor() as cur:
            cur.executemany("INSERT INTO lens_holdings (snapshot, symbol, sector, quantity, average_price, price) VALUES (%s,%s,%s,%s,%s,%s)",
                            [(snapshot, *row) for row in df[["Symbol","Sector","Quantity","Average","Price"]].itertuples(index=False, name=None)])
    st.success(f"Saved snapshot {snapshot}")
