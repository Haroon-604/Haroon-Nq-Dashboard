import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import datetime

# Auto-refresh the whole page every 15 minutes (900 seconds)
st.markdown('<meta http-equiv="refresh" content="900">', unsafe_allow_html=True)

st.set_page_config(page_title="Haroon's NQ Dashboard", layout="wide")
st.title("📊 Haroon's NQ Macro & Tech Dashboard")
st.caption("Live from Yahoo Finance • auto-refreshes every 15 min")

# Manual refresh button (top)
if st.button("🔄 Refresh data now"):
    st.cache_data.clear()
    st.rerun()

# ---- FETCH MACRO DATA ----
dxy_h = yf.Ticker("DX-Y.NYB").history(period="1mo", interval="1d")
vix_h = yf.Ticker("^VIX").history(period="1mo", interval="1d")
tnx_h = yf.Ticker("^TNX").history(period="1mo", interval="1d")

def last(df):
    return round(df['Close'].iloc[-1], 2) if not df.empty else "N/A"

# ---- LIVE NUMBERS & CHARTS ----
st.subheader("🌍 Live Macro & 1-Month Trend")
c1, c2, c3 = st.columns(3)

with c1:
    st.metric("DXY (US Dollar)", f"${last(dxy_h)}")
    st.line_chart(dxy_h['Close'] if not dxy_h.empty else None)
with c2:
    st.metric("VIX (Volatility)", f"{last(vix_h)}")
    st.line_chart(vix_h['Close'] if not vix_h.empty else None)
with c3:
    st.metric("10-Year Yield", f"{last(tnx_h)}%")
    st.line_chart(tnx_h['Close'] if not tnx_h.empty else None)

st.markdown("---")

# ---- FRESH LIVE NEWS SECTION ----
st.subheader("📰 Live NQ / Tech / Macro News")
st.caption("Pulled live from Yahoo Finance & MarketWatch")

# 1. Pull live news directly from Yahoo Finance for key tickers
tickers_to_scan = ['^NDX', 'QQQ', 'SOXX', 'NVDA', 'TSM', 'AMD'] 
yahoo_news = []
for t in tickers_to_scan:
    try:
        news_list = yf.Ticker(t).news
        for item in news_list[:3]: # Top 3 per ticker
            pub_time = datetime.datetime.fromtimestamp(item.get('providerPublishTime', 0)).strftime('%m-%d %H:%M')
            yahoo_news.append({
                "Headline": item.get('title', ''),
                "Link": item.get('link', ''),
                "Time": pub_time,
                "Source": item.get('publisher', 'Yahoo')
            })
    except:
        pass

# 2. Pull from faster RSS feeds for broader macro
keywords = ['tariff', 'semi', 'chip', 'nvda', 'amd', 'tsm', 'apple', 'microsoft',
            'google', 'amazon', 'meta', 'tesla', 'tech war', 'yield', 'bond',
            'fed', 'nasdaq', 'nq', 'interest rate', 'inflation', 'cpi', 'jobs', 'market', 'rally', 'sell-off']

rss_urls = [
    "https://feeds.marketwatch.com/marketwatch/marketpulse/",
    "https://finance.yahoo.com/news/rssindex",
    "https://www.investing.com/rss/news_301.rss"
]

rss_news = []
for url in rss_urls:
    feed = feedparser.parse(url)
    for entry in feed.entries[:20]: # Scan top 20 headlines
        if any(k in entry.title.lower() for k in keywords):
            rss_news.append({"Headline": entry.title, "Link": entry.link, "Time": entry.get('published', ''), "Source": "RSS"})

# Combine and remove duplicates
all_news = yahoo_news + rss_news
seen = set()
unique_news = []
for item in all_news:
    if item['Headline'] not in seen:
        seen.add(item['Headline'])
        unique_news.append(item)

if unique_news:
    for item in unique_news[:15]: # Show top 15 freshest headlines
        st.markdown(f"🔹 **{item['Headline']}**")
        st.markdown(f"   ↗ [Read]({item['Link']}) | *{item['Time']}*")
        st.markdown("---")
else:
    st.info("No major news right now.")

st.markdown("---")

# ---- CHECKLIST ----
st.markdown("### 📌 Haroon's Pre-Trade Checklist (10:00 AM EST)")
st.markdown("- [ ] Checked Daily Chart for S/R?")
st.markdown("- [ ] Max 2 trades | DLL: $500 | DTP: $750")
st.markdown("- [ ] SL > 25pts → 1 MNQ only")
