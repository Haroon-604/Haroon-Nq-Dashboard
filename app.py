import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import urllib.request
import time
from datetime import datetime, timezone, timedelta

st.markdown('<meta http-equiv="refresh" content="900">', unsafe_allow_html=True)
st.set_page_config(page_title="Haroon's NQ Dashboard", layout="wide")

# ---- Compact CSS (smaller text, tight spacing) ----
st.markdown("""<style>
  .compact-news { font-size:0.80rem; line-height:1.2; margin:0 0 0.30rem 0; }
  .compact-news a { text-decoration:none; color:#1f77b4; }
  .compact-news .ts { color:#999; font-size:0.66rem; }
  .macro-strip { font-size:0.82rem; color:#555; margin-bottom:0.5rem; }
  .macro-strip b { color:#111; }
  div[data-testid="stMetricValue"] { font-size:1.1rem; }
</style>""", unsafe_allow_html=True)

st.title("📊 Haroon's NQ Macro & Tech Dashboard")
now_est = datetime.now(timezone.utc) - timedelta(hours=5)
st.caption(f"⏱️ Updated: {now_est.strftime('%b %d, %I:%M %p')} EST  •  auto 15 min")

if st.button("🔄 Refresh now"):
    st.cache_data.clear()
    st.rerun()

# ============ FETCH MACRO ============
dxy_h = yf.Ticker("DX-Y.NYB").history(period="1mo", interval="1d")
vix_h = yf.Ticker("^VIX").history(period="1mo", interval="1d")
tnx_h = yf.Ticker("^TNX").history(period="1mo", interval="1d")

def last(df):
    return round(df['Close'].iloc[-1], 2) if not df.empty else "N/A"

tab1, tab2 = st.tabs(["📊 Macro & Charts", "📰 Live News"])

# ---- TAB 1: CHARTS ----
with tab1:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("DXY", f"${last(dxy_h)}")
        st.line_chart(dxy_h['Close'] if not dxy_h.empty else None)
    with c2:
        st.metric("VIX", f"{last(vix_h)}")
        st.line_chart(vix_h['Close'] if not vix_h.empty else None)
    with c3:
        st.metric("10Y Yield", f"{last(tnx_h)}%")
        st.line_chart(tnx_h['Close'] if not tnx_h.empty else None)

# ---- TAB 2: COMPACT NEWS ----
with tab2:
    # thin macro-number strip so numbers stay on screen
    soxx_h = yf.Ticker("SOXX").history(period="1d")
    st.markdown(
        f'<div class="macro-strip"><b>DXY</b> ${last(dxy_h)} &nbsp;·&nbsp; '
        f'<b>VIX</b> {last(vix_h)} &nbsp;·&nbsp; <b>10Y</b> {last(tnx_h)}% &nbsp;·&nbsp; '
        f'<b>SOXX</b> ${last(soxx_h)}</div>',
        unsafe_allow_html=True)

    keywords = [
        'tariff', 'semi', 'chip', 'nvda', 'amd', 'tsm', 'apple', 'microsoft',
        'google', 'amazon', 'meta', 'tesla', 'tech war', 'yield', 'bond', 'fed',
        'nasdaq', 'nq', 'interest rate', 'inflation', 'cpi', 'jobs', 'market',
        'rally', 'sell-off', 'stock', 's&p', 'dow', 'export', 'ban'
    ]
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
            raw = urllib.request.urlopen(
                urllib.request.Request(busted, headers=headers), timeout=10
            ).read()
            for entry in feedparser.parse(raw).entries[:15]:
                title = entry.get('title', '')
                if not any(k in title.lower() for k in keywords):
                    continue
                pub = entry.get('published_parsed')
                if pub:
                    dt = datetime(*pub[:6], tzinfo=timezone.utc)
                    if (now_utc - dt).total_seconds() / 3600 > 36:
                        continue
                    disp = (dt - timedelta(hours=5)).strftime('%b %d %I:%M%p')
                else:
                    disp = 'recent'
                    dt = now_utc
                items.append({
                    "Headline": title,
                    "Link": entry.get('link', '#'),
                    "Time": disp,
                    "_dt": dt
                })
        except Exception:
            pass

    seen = set()
    fresh = []
    for it in sorted(items, key=lambda x: x["_dt"], reverse=True):
        if it["Headline"] not in seen:
            seen.add(it["Headline"])
            fresh.append(it)

    if fresh:
        st.success(f"✅ {len(fresh)} fresh headlines")
        cols = st.columns(2)
        for i, it in enumerate(fresh[:40]):
            with cols[i % 2]:
                st.markdown(
                    f'<div class="compact-news"><a href="{it["Link"]}" target="_blank">'
                    f'🔹 {it["Headline"]}</a> '
                    f'<span class="ts">· {it["Time"]} EST</span></div>',
                    unsafe_allow_html=True
                )
    else:
        st.warning("No fresh headlines in last 36h. Hit 🔄 Refresh.")

# ---- CHECKLIST (compact) ----
st.markdown("---")
st.markdown(
    "📌 **10:00 AM EST check:** Daily S/R ✓ · Max 2 trades · DLL $500 / DTP $750 · SL>25pts → 1 MNQ",
    unsafe_allow_html=True
)
