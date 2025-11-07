import streamlit as st
import pandas as pd
import yfinance as yf
from datetime import date, timedelta

st.set_page_config(page_title="Nifty & Sensex Dashboard", layout="wide")
st.title("📈 Nifty 50 & Sensex Dashboard")

# --- Settings
INDEXES = {
    "Nifty 50": "^NSEI",   # Yahoo: Nifty
    "Sensex": "^BSESN"     # Yahoo: Sensex
}

# --- Helper: download index data
@st.cache_data
def get_index_history(ticker, period="6mo", interval="1d"):
    t = yf.Ticker(ticker)
    hist = t.history(period=period, interval=interval)
    hist.index = hist.index.tz_localize(None)
    return hist

# --- Show index metrics
cols = st.columns(len(INDEXES))
for col, (name, ticker) in zip(cols, INDEXES.items()):
    with col:
        data = get_index_history(ticker, period="5d", interval="1d")
        if not data.empty:
            last = data['Close'].iloc[-1]
            prev = data['Close'].iloc[-2] if len(data) > 1 else last
            change = last - prev
            pct = (change / prev) * 100 if prev != 0 else 0
            st.metric(label=f"{name}", value=f"{last:,.2f}", delta=f"{pct:.2f}%")
        else:
            st.write(f"No data for {ticker}")

# --- Select index for plotting
st.markdown("---")
selected_index = st.selectbox("Select index to view history", list(INDEXES.keys()), index=0)
period = st.selectbox("Period", ["1mo", "3mo", "6mo", "1y", "2y"], index=2)
interval = st.selectbox("Interval", ["1d", "1wk", "1mo"], index=0)

hist = get_index_history(INDEXES[selected_index], period=period, interval=interval)
st.line_chart(hist['Close'])

# --- Nifty Constituents (sample)
st.markdown("---")
st.header("📊 Nifty 50 Constituents & Recommendations")

nifty_example = [
    "RELIANCE.NS","HDFCBANK.NS","ICICIBANK.NS","TCS.NS","INFY.NS","KOTAKBANK.NS",
    "HINDUNILVR.NS","SBIN.NS","LT.NS","AXISBANK.NS"
]

@st.cache_data
def fetch_quotes(ticker_list):
    df = yf.download(ticker_list, period="10d", interval="1d", progress=False)
    if isinstance(df.columns, pd.MultiIndex):
        closes = df['Close']
    else:
        closes = df
    return closes

# --- New Function: Generate Buy/Sell Recommendations
def generate_signals(closes):
    last = closes.iloc[-1]
    prev = closes.iloc[-3] if len(closes) >= 3 else closes.iloc[-1]
    pct_change = ((last - prev) / prev) * 100
    recs = []
    for change in pct_change:
        if change > 2:
            recs.append("Buy 🟢")
        elif change < -2:
            recs.append("Sell 🔴")
        else:
            recs.append("Hold ⚪")
    result = pd.DataFrame({
        "Ticker": closes.columns,
        "Last Close": [f"{v:,.2f}" for v in last.values],
        "Change(3D%)": [f"{v:.2f}%" for v in pct_change.values],
        "Recommendation": recs
    })
    return result

# --- Fetch and display
with st.spinner("Fetching live data..."):
    closes = fetch_quotes(nifty_example)
    signals = generate_signals(closes)

# --- Highlight with colors
def highlight_recommendation(row):
    color = ""
    if "Buy" in row["Recommendation"]:
        color = "background-color: #c6efce;"  # light green
    elif "Sell" in row["Recommendation"]:
        color = "background-color: #ffc7ce;"  # light red
    elif "Hold" in row["Recommendation"]:
        color = "background-color: #ffeb9c;"  # light yellow
    return [color] * len(row)

styled_df = signals.style.apply(highlight_recommendation, axis=1)
st.dataframe(styled_df, use_container_width=True)

st.markdown("*Note:* Recommendations are based on simple 3-day momentum and not financial advice. Use official APIs for real-time trading decisions.")
