import streamlit as st
import pandas as pd
import matplotlib.pyplot as plt
from datetime import date
from data_provider import SYMBOLS, demo_data, yahoo_data
from trading_engine import run_backtest

st.set_page_config(page_title="Stock Market Analysis", page_icon="📈", layout="wide")
st.title("📈 Stock Market Analysis & Algorithmic Trading")
st.caption("BCA project application | Educational backtesting only — no live orders")

with st.sidebar:
    st.header("Backtest settings")
    source = st.radio("Market data source", ["Demo data (offline)", "Yahoo Finance (online)"])
    selected = st.multiselect("Select stocks", list(SYMBOLS), default=list(SYMBOLS))
    start = st.date_input("Evaluation start", value=date(2026, 7, 1))
    end = st.date_input("Evaluation end", value=date(2026, 8, 31))
    capital = st.number_input("Initial virtual capital (₹)", min_value=1000, value=10000, step=1000)
    allocation = st.slider("Capital allocation per trade (%)", 10, 98, 95) / 100
    sl = st.slider("Stop-loss (%)", 0.5, 10.0, 2.5, 0.5) / 100
    target = st.slider("Take-profit (%)", 1.0, 20.0, 6.0, 0.5) / 100
    run = st.button("Run backtest", type="primary", use_container_width=True)

if start >= end:
    st.error("End date must be later than start date.")
    st.stop()
if not selected:
    st.warning("Select at least one stock.")
    st.stop()

if run or "results" not in st.session_state:
    results = {}
    progress = st.progress(0)
    status = st.empty()
    for i, symbol in enumerate(selected):
        status.write(f"Processing {symbol}…")
        try:
            fetch_start = (pd.Timestamp(start) - pd.Timedelta(days=100)).date()
            fetch_end = (pd.Timestamp(end) + pd.Timedelta(days=1)).date()
            if source.startswith("Demo"):
                raw = demo_data(symbol, str(fetch_start), str(fetch_end))
            else:
                raw = yahoo_data(symbol, str(fetch_start), str(fetch_end))
            raw = raw.loc[(raw.index >= pd.Timestamp(fetch_start)) & (raw.index <= pd.Timestamp(end))]
            _, trades, equity, metrics = run_backtest(
                raw, symbol, capital, allocation, sl, target
            )
            results[symbol] = {"trades": trades, "equity": equity, "metrics": metrics, "prices": raw}
        except Exception as e:
            st.error(f"{symbol}: {e}")
        progress.progress((i + 1) / len(selected))
    status.empty()
    st.session_state["results"] = results
    st.session_state["source"] = source

results = st.session_state.get("results", {})
if not results:
    st.info("Choose your settings and click **Run backtest**.")
    st.stop()

st.warning("Demo data is synthetic. Yahoo Finance data is provider-supplied and may be delayed or unavailable. All trades and P&L shown here are simulated.")
rows = []
all_trades, curves = [], []
for sym, result in results.items():
    m = result["metrics"]
    rows.append({"Symbol": sym, **{k: round(v, 2) if isinstance(v, float) else v for k, v in m.items()}})
    if not result["trades"].empty:
        all_trades.append(result["trades"])
    if not result["equity"].empty:
        curves.append((sym, result["equity"]["Equity"]))

summary = pd.DataFrame(rows)
st.subheader("Portfolio summary")
c1, c2, c3, c4 = st.columns(4)
total_pnl = summary["Net P&L"].sum()
c1.metric("Combined net P&L*", f"₹{total_pnl:,.2f}")
c2.metric("Stocks analysed", len(summary))
c3.metric("Completed trades", int(summary["Total Trades"].sum()))
c4.metric("Average win rate", f"{summary['Win Rate (%)'].mean():.1f}%")
st.caption("*Per-symbol runs each start with the selected initial capital; combined P&L is the sum of independent symbol simulations, not a shared portfolio ledger.")
st.dataframe(summary, use_container_width=True, hide_index=True)

st.subheader("Equity curves")
fig, ax = plt.subplots(figsize=(11, 4.5))
for sym, series in curves:
    ax.plot(series.index, series.values, label=sym)
ax.set_ylabel("Virtual equity (₹)")
ax.set_xlabel("Date")
ax.grid(True, alpha=.25)
ax.legend(ncol=3)
st.pyplot(fig)
plt.close(fig)

st.subheader("Technical indicators")
chosen = st.selectbox("Inspect stock", list(results.keys()))
res = results[chosen]
prices = res["prices"]
from trading_engine import add_indicators
ind = add_indicators(prices)
fig2, (ax1, ax2) = plt.subplots(2, 1, figsize=(11, 7), sharex=True, gridspec_kw={"height_ratios":[3,1]})
ax1.plot(ind.index, ind["Close"], label="Close")
ax1.plot(ind.index, ind["SMA20"], label="SMA 20")
ax1.plot(ind.index, ind["SMA50"], label="SMA 50")
ax1.plot(ind.index, ind["BB_upper"], linestyle="--", alpha=.5, label="BB upper")
ax1.plot(ind.index, ind["BB_lower"], linestyle="--", alpha=.5, label="BB lower")
ax1.set_title(f"{chosen} — price and indicators")
ax1.legend(ncol=4)
ax1.grid(True, alpha=.2)
ax2.plot(ind.index, ind["RSI"], label="RSI 14")
ax2.axhline(70, linestyle="--", alpha=.5)
ax2.axhline(30, linestyle="--", alpha=.5)
ax2.set_ylim(0,100)
ax2.legend()
ax2.grid(True, alpha=.2)
st.pyplot(fig2)
plt.close(fig2)

st.subheader("Trade log")
trades = pd.concat(all_trades, ignore_index=True) if all_trades else pd.DataFrame()
if trades.empty:
    st.info("No completed trades were generated for the selected settings and data.")
else:
    st.dataframe(trades, use_container_width=True, hide_index=True)
    st.download_button("Download trade log CSV", trades.to_csv(index=False).encode("utf-8"),
                       file_name="simulated_trade_log.csv", mime="text/csv")
st.download_button("Download summary CSV", summary.to_csv(index=False).encode("utf-8"),
                   file_name="backtest_summary.csv", mime="text/csv")
