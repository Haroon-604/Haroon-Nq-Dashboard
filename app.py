import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
from datetime import datetime
import pytz

st.set_page_config(page_title="Haroon's NQ Macro Dashboard", layout="wide")
st.title("📊 Haroon's NQ Macro & Tech Dashboard")
st.caption("Live cloud dashboard. Auto-refreshes every 5 minutes.")

# LIVE MACRO NUMBERS
st.subheader("🌍 Live Macro Indicators")
col1, col2, col3 = st.columns(3)

dxy = yf.Ticker("DX-Y.NYB").history(period="1d")
vix = yf.Ticker("^VIX").history(period="1d")
tnx = yf.Ticker("^TNX").history(period="1d")

def get_price(df):
    return round(df['Close'].iloc[-1], 2) if not df.empty else "N/A"

with col1:
    st.metric("DXY (US Dollar)", f"${get_price(dxy)}")
with col2:
    st.metric("VIX (Volatility)", f"{get_price(vix)}")
with col3:
    st.metric("10-Year Yield", f"{get_price(tnx)}%")

st.markdown("---")

# FILTERED NEWS
st.subheader("📰 NQ / Tech / Macro News Filter")
st.caption("Scanning: Tariffs, Semis, Mag 7, Tech War, Bonds, Fed")

keywords = ['tariff', 'semi', 'chip', 'nvda', 'amd', 'tsm', 'apple', 'microsoft', 
            'google', 'amazon', 'meta', 'tesla', 'tech war', 'yield', 'bond', 
            'fed', 'nasdaq', 'nq', 'interest rate']

rss_urls = [
    "https://www.reuters.com/technology/rss/",
    "https://feeds.marketwatch.com/marketwatch/topstories/",
    "https://www.cnbc.com/id/19794221/device/rss/rss.html"
]

news_items = []
for url in rss_urls:
    feed = feedparser.parse(url)
    for entry in feed.entries[:15]:
        if any(k in entry.title.lower() for k in keywords):
            news_items.append({"Headline": entry.title, "Link": entry.link, "Time": entry.get('published', '')})

if news_items:
    df = pd.DataFrame(news_items).drop_duplicates(subset=["Headline"])
    for _, row in df.iterrows():
        st.markdown(f"🔹 **{row['Headline']}**")
        st.markdown(f"   ↗ [Read]({row['Link']}) | *{row['Time']}*")
        st.markdown("---")
else:
    st.info("No major NQ/Semi/Macro news right now.")

st.markdown("### 📌 Haroon's Pre-Trade Checklist (10:00 AM EST)")
st.markdown("- [ ] Checked Daily Chart for S/R?")
st.markdown("- [ ] Max 2 trades | DLL: $500 | DTP: $750")
st.markdown("- [ ] SL > 25pts → 1 MNQ only")
