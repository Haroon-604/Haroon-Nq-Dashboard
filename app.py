import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import urllib.request
import time
from datetime import datetime, timezone, timedelta

# Auto-refresh page every 15 min
st.markdown('<meta http-equiv="refresh" content="900">', unsafe_allow_html=True)

st.set_page_config(page_title="Haroon's NQ Dashboard", layout="wide")
st.title("📊 Haroon's NQ Macro & Tech Dashboard")

# Visible freshness clock (EST)
now_est = datetime.now(timezone.utc) - timedelta(hours=5)
st.caption(f"⏱️ Last updated: {now_est.strftime('%b %d, %I:%M %p')} EST  •  auto-refresh 15 min")

if st.button("🔄 Refresh data now"):
    st.cache_data.clear()
    st.rerun()

# ============ FETCH MACRO DATA ============
dxy_h = yf.Ticker("DX-Y.NYB").history(period="1mo", interval="1d")
vix_h = yf.Ticker("^VIX").history(period="1mo", interval="1d")
tnx_h = yf.Ticker("^TNX").history(period="1mo", interval="1d")

def last(df):
    return round(df['Close'].iloc[-1], 2) if not df.empty else "N/A"

# ============ CREATE TABS ============
tab1, tab2 = st.tabs(["📊 Macro & Charts", "📰 Live News Feed"])

# ---- TAB 1: MACRO & CHARTS ----
with tab1:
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

# ---- TAB 2: NEWS FEED ----
with tab2:
    st.subheader("📰 Live NQ / Tech / Macro News")
    st.caption("Only headlines from the last 36 hours • Yahoo Finance live feeds")

    keywords = ['tariff', 'semi', 'chip', 'nvda', 'amd', 'tsm', 'apple', 'microsoft',
                'google', 'amazon', 'meta', 'tesla', 'tech war', 'yield', 'bond',
                'fed', 'nasdaq', 'nq', 'interest rate', 'inflation', 'cpi', 'jobs',
                'market', 'rally', 'sell-off', 'stock', 's&p', 'dow', 'export', 'ban']

    feed_urls = [
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^NDX&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=QQQ&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=SOXX&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=NVDA&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=AMD&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=TSM&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^VIX&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=DX-Y.NYB&region=US&lang=en-US",
        "https://feeds.finance.yahoo.com/rss/2.0/headline?s=^TNX&region=US&lang=en-US",
        "https://feeds.marketwatch.com/marketwatch/marketpulse/",
        "https://www.cnbc.com/id/100003114/device/rss/rss.html",
    ]

    headers = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64)"}
    now_utc = datetime.now(timezone.utc)
    items = []

    for url in feed_urls:
        try:
            busted = url + ("&" if "?" in url else "?") + f"cb={int(time.time())}"
            req = urllib.request.Request(busted, headers=headers)
            raw = urllib.request.urlopen(req, timeout=10).read()
            feed = feedparser.parse(raw)
            for entry in feed.entries[:15]:
                title = entry.get('title', '')
                if not any(k in title.lower() for k in keywords):
                    continue
                pub = entry.get('published_parsed')
                if pub:
                    dt = datetime(*pub[:6], tzinfo=timezone.utc)
                    age_h = (now_utc - dt).total_seconds() / 3600
                    if age_h > 36:
                        continue
                    disp = (dt - timedelta(hours=5)).strftime('%b %d, %I:%M %p')
                else:
                    disp = entry.get('published', 'recent')
                items.append({"Headline": title, "Link": entry.get('link', '#'),
                              "Time": disp, "_dt": (datetime(*pub[:6], tzinfo=timezone.utc) if pub else now_utc)})
        except Exception:
            pass

    seen = set()
    fresh = []
    for it in sorted(items, key=lambda x: x["_dt"], reverse=True):
        if it["Headline"] not in seen:
            seen.add(it["Headline"])
            fresh.append(it)

    if fresh:
        st.success(f"✅ {len(fresh)} fresh headlines found")
        # Put news in a scrollable box so it doesn't take up the whole page
        with st.container(height=500): 
            for it in fresh[:25]:
                st.markdown(f"🔹 **{it['Headline']}**")
                st.markdown(f"   ↗ [Read]({it['Link']}) | *{it['Time']} EST*")
                st.markdown("---")
    else:
        st.warning("No fresh headlines in last 36h — market may be quiet. Hit 🔄 Refresh.")

# ============ CHECKLIST (Always visible at bottom) ============
st.markdown("---")
st.markdown("### 📌 Haroon's Pre-Trade Checklist (10:00 AM EST)")
st.markdown("- [ ] Checked Daily Chart for S/R?")
st.markdown("- [ ] Max 2 trades | DLL: $500 | DTP: $750")
st.markdown("- [ ] SL > 25pts → 1 MNQ only")          
