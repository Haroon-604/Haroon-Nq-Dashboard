import streamlit as st
import yfinance as yf
import feedparser
import pandas as pd
import urllib.request
import time
import plotly.graph_objects as go
from datetime import datetime, timezone, timedelta

st.markdown('<meta http-equiv="refresh" content="900">', unsafe_allow_html=True)
st.set_page_config(page_title="Haroon's NQ Dashboard", layout="wide")

# ---- Compact CSS ----
st.markdown("""<style>
  .compact-news { font-size:0.80rem; line-height:1.2; margin:0 0 0.30rem 0; }
  .compact-news a { text-decoration:none; color:#1f77b4; }
  .compact-news .ts { color:#999; font-size:0.66rem; }
  .macro-strip { font-size:0.82rem; color:#555; margin-bottom:0.5rem; }
  .macro-strip b { color:#111; }
  div[data-testid="stMetricValue"] { font-size:1.1rem; }
  .checklist-header { font-size: 0.85rem; font-weight: bold; color: #111; margin-top: 0.8rem; margin-bottom: 0.3rem; border-bottom: 1px solid #e0e0e0; padding-bottom: 0.2rem; }
  .checklist-item { font-size: 0.80rem; line-height: 1.3; margin: 0 0 0.25rem 0; color: #333; }
  .checklist-item b { color: #000; }
  .checklist-item .highlight { color: #d9534f; font-weight: bold; }
  .checklist-item .good { color: #28a745; font-weight: bold; }
</style>""", unsafe_allow_html=True)

st.title("📊 Haroon's NQ Macro & Tech Dashboard")
now_est = datetime.now(timezone.utc) - timedelta(hours=5)
st.caption(f"⏱️ Updated: {now_est.strftime('%b %d, %I:%M %p')} EST  •  auto 15 min")

if st.button("🔄 Refresh now"):
    st.cache_data.clear()
    st.rerun()

# ============ TIMEFRAME SELECTOR ============
timeframe = st.selectbox("📅 Chart Timeframe", ["1 Hour", "Daily", "Weekly"], index=1)
tf_map = {
    "1 Hour": {"interval": "1h", "period": "1mo"},
    "Daily": {"interval": "1d", "period": "6mo"},
    "Weekly": {"interval": "1wk", "period": "2y"}
}
params = tf_map[timeframe]

# ---- CHART DATA ----
dxy_h = yf.Ticker("DX-Y.NYB").history(period=params["period"], interval=params["interval"])
vxn_h = yf.Ticker("^VXN").history(period=params["period"], interval=params["interval"])
tnx_h = yf.Ticker("^TNX").history(period=params["period"], interval=params["interval"])

# ---- DAILY DATA ----
dxy_d = yf.Ticker("DX-Y.NYB").history(period="6mo", interval="1d")
vxn_d = yf.Ticker("^VXN").history(period="6mo", interval="1d")
tnx_d = yf.Ticker("^TNX").history(period="6mo", interval="1d")
nq_d  = yf.Ticker("QQQ").history(period="6mo", interval="1d")
soxx_d = yf.Ticker("SOXX").history(period="6mo", interval="1d")

# ---- HELPER FUNCTIONS ----
def last(df):
    return round(df['Close'].iloc[-1], 2) if not df.empty else "N/A"

def get_delta(df):
    if df.empty or len(df) < 2: return 0
    return round(df['Close'].iloc[-1] - df['Close'].iloc[-2], 2)

def get_pct_change(df):
    if df.empty or len(df) < 2: return 0
    prev = df['Close'].iloc[-2]
    if prev == 0: return 0
    return round(((df['Close'].iloc[-1] - prev) / prev) * 100, 2)

def safe_corr(d1, d2, window=20):
    if d1.empty or d2.empty or len(d1) < window or len(d2) < window:
        return 0.00
    a = pd.Series(d1['Close'].values, index=[t.date() for t in d1.index])
    b = pd.Series(d2['Close'].values, index=[t.date() for t in d2.index])
    comb = pd.concat([a, b], axis=1, join='inner').dropna()
    if len(comb) < window:
        return 0.00
    c = comb.iloc[:, 0].rolling(window).corr(comb.iloc[:, 1]).dropna()
    return round(c.iloc[-1], 2) if not c.empty else 0.00

def candle_chart(df, name):
    if df.empty:
        st.info(f"No data for {name}")
        return
    fig = go.Figure()
    fig.add_trace(go.Candlestick(
        x=df.index, open=df["Open"], high=df["High"], low=df["Low"], close=df["Close"],
        name=name, increasing_line_color="#00e676", increasing_fillcolor="#00e676",
        decreasing_line_color="#ff1744", decreasing_fillcolor="#ff1744", line=dict(width=1),
    ))
    last_close = df["Close"].iloc[-1]
    fig.add_hline(y=last_close, line_dash="dot", line_color="#4fc3f7",
                  annotation_text=f"{round(last_close,2)}", annotation_position="right", annotation_font_color="#4fc3f7")
    fig.update_layout(
        paper_bgcolor="#0d0d0d", plot_bgcolor="#0d0d0d", height=350, margin=dict(l=0, r=5, t=25, b=0),
        xaxis_rangeslider_visible=False, showlegend=False,
        title=dict(text=name, font=dict(size=13, color="#bbbbbb")),
        dragmode='pan'
    )
    fig.update_xaxes(gridcolor="#1a3a4a", gridwidth=1, rangebreaks=[dict(bounds=["sat", "mon"])], tickfont=dict(color="#777"))
    fig.update_yaxes(side="right", gridcolor="#1a3a4a", gridwidth=1, tickfont=dict(color="#777"))
    st.plotly_chart(fig, use_container_width=True)

# ============ MACRO ALERT BOX ============
dxy_pct = get_pct_change(dxy_d)
vxn_pct = get_pct_change(vxn_d)
tnx_pct = get_pct_change(tnx_d)

alerts = []
if vxn_pct >= 5: alerts.append(f"🚨 VXN SPIKING (+{vxn_pct}%) — Extreme fear surging. Do not short NQ.")
if dxy_pct >= 1.0: alerts.append(f"💵 Dollar Surging (+{dxy_pct}%) — Risk-off environment. NQ under pressure.")
if tnx_pct >= 2.5: alerts.append(f"📈 Yields Spiking (+{tnx_pct}%) — Tech stocks will struggle.")

if alerts:
    st.error("\n\n".join(alerts))
else:
    st.success("✅ Macro trends are calm. No violent daily moves detected.")

# ============ TABS ============
tab1, tab2, tab3 = st.tabs(["📊 Macro & Charts", "📰 Live News", "🤖 Intermarket Monitor"])

# ---- TAB 1: CHARTS ----
with tab1:
    c1, c2, c3 = st.columns(3)
    with c1:
        st.metric("DXY", f"${last(dxy_h)}", delta=get_delta(dxy_h))
        candle_chart(dxy_h, "DXY")
    with c2:
        st.metric("VXN (Nasdaq Vol)", f"{last(vxn_h)}", delta=get_delta(vxn_h))
        candle_chart(vxn_h, "VXN")
    with c3:
        st.metric("10Y Yield", f"{last(tnx_h)}%", delta=get_delta(tnx_h))
        candle_chart(tnx_h, "US 10Y")

    st.markdown("---")
    st.markdown("### 🎯 NQ Mean Reversion Levels (Daily)")
    ndx_data = yf.Ticker("^NDX").history(period="5d", interval="1d")
    if not ndx_data.empty and len(ndx_data) >= 2:
        prev_high = round(ndx_data['High'].iloc[-2], 2)
        prev_low = round(ndx_data['Low'].iloc[-2], 2)
        prev_close = round(ndx_data['Close'].iloc[-2], 2)
        current_price = round(ndx_data['Close'].iloc[-1], 2)
        daily_range = round(prev_high - prev_low, 2)
        lev1, lev2, lev3, lev4 = st.columns(4)
        with lev1: st.metric("Prev High", f"{prev_high}")
        with lev2: st.metric("Prev Low", f"{prev_low}")
        with lev3: st.metric("Prev Close", f"{prev_close}")
        with lev4: st.metric("Daily Range", f"{daily_range} pts")
        mid_point = round((prev_high + prev_low) / 2, 2)
        if current_price > prev_high:
            st.info(f"🚀 **Above yesterday's high ({prev_high}).** Breakout mode — do NOT short. Wait for a retest of {prev_high} as support.")
        elif current_price < prev_low:
            st.error(f"🩸 **Below yesterday's low ({prev_low}).** Breakdown — do NOT catch the knife. Wait for a reclaim of {prev_low}.")
        elif current_price > mid_point:
            st.success(f"🟢 **Upper half of range.** Bias bullish. Look for pullbacks to {mid_point} / {prev_close} to go LONG.")
        else:
            st.warning(f"🔴 **Lower half of range.** Bias bearish. Look for rallies to {mid_point} / {prev_close} to go SHORT.")
    else:
        st.warning("Waiting for market data to calculate levels...")

# ---- TAB 2: COMPACT NEWS ----
with tab2:
    st.markdown(
        f'<div class="macro-strip"><b>DXY</b> ${last(dxy_d)} &nbsp;·&nbsp; '
        f'<b>VXN</b> {last(vxn_d)} &nbsp;·&nbsp; <b>10Y</b> {last(tnx_d)}% &nbsp;·&nbsp; '
        f'<b>SOXX</b> ${last(soxx_d)}</div>', unsafe_allow_html=True)

    keywords = ['tariff', 'semi', 'chip', 'nvda', 'amd', 'tsm', 'apple', 'microsoft', 'google', 'amazon', 'meta', 'tesla', 'tech war', 'yield', 'bond', 'fed', 'nasdaq', 'nq', 'interest rate', 'inflation', 'cpi', 'jobs', 'market', 'rally', 'sell-off', 'stock', 's&p', 'dow', 'export', 'ban']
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
            raw = urllib.request.urlopen(urllib.request.Request(busted, headers=headers), timeout=10).read()
            for entry in feedparser.parse(raw).entries[:15]:
                title = entry.get('title', '')
                if not any(k in title.lower() for k in keywords): continue
                pub = entry.get('published_parsed')
                if pub:
                    dt = datetime(*pub[:6], tzinfo=timezone.utc)
                    if (now_utc-dt).total_seconds()/3600 > 36: continue
                    disp = (dt - timedelta(hours=5)).strftime('%b %d %I:%M%p')
                else:
                    disp = 'recent'; dt = now_utc
                items.append({"Headline":title,"Link":entry.get('link','#'),"Time":disp,"_dt":dt})
        except Exception: pass

    seen=set(); fresh=[]
    for it in sorted(items, key=lambda x:x["_dt"], reverse=True):
        if it["Headline"] not in seen: seen.add(it["Headline"]); fresh.append(it)

    if fresh:
        st.success(f"✅ {len(fresh)} fresh headlines")
        cols = st.columns(2)
        for i, it in enumerate(fresh[:40]):
            with cols[i % 2]:
                st.markdown(f'<div class="compact-news"><a href="{it["Link"]}" target="_blank">🔹 {it["Headline"]}</a> <span class="ts">· {it["Time"]} EST</span></div>', unsafe_allow_html=True)
    else:
        st.warning("No fresh headlines in last 36h. Hit 🔄 Refresh.")

# ---- TAB 3: INTERMARKET MONITOR ----
with tab3:
    st.markdown("### 🤖 Mean Reversion Intermarket Monitor")
    st.caption("Always uses DAILY data for the 20-day correlation, regardless of chart timeframe.")

    vxn_now = round(vxn_d['Close'].iloc[-1], 2) if not vxn_d.empty else 0
    tnx_now = round(tnx_d['Close'].iloc[-1], 2) if not tnx_d.empty else 0
    dxy_now = round(dxy_d['Close'].iloc[-1], 2) if not dxy_d.empty else 0
    corr_20d = safe_corr(nq_d, vxn_d)

    col1, col2, col3, col4 = st.columns(4)
    with col1: st.metric("VXN (Nasdaq Fear)", f"{vxn_now}", delta=get_delta(vxn_d))
    with col2: st.metric("10Y Yield", f"{tnx_now}%", delta=get_delta(tnx_d))
    with col3: st.metric("DXY", f"${dxy_now}", delta=get_delta(dxy_d))
    with col4: st.metric("20D NQ/VXN Corr", f"{corr_20d}")
# ================= VXN RISING ALERT =================
def _vxn_beep():
    import io, wave, struct, math
    rate, buf = 22050, io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    def tone(freq, dur, vol=0.55):
        n = int(rate * dur)
        for i in range(n):
            env = min(1.0, i / 220, (n - i) / 440)
            w.writeframes(struct.pack("<h", int(vol * 32767 * env * math.sin(2 * math.pi * freq * i / rate))))
    tone(880, 0.12); tone(1175, 0.25)   # rising "fear building" chirp
    w.close()
    return buf.getvalue()

if "vxn_prev"  not in st.session_state: st.session_state.vxn_prev  = None
if "vxn_armed" not in st.session_state: st.session_state.vxn_armed = False

_btn = st.button("🔕 Arm VXN alert" if not st.session_state.vxn_armed
                 else "🔔 VXN alert ON (click to mute)", key="vxn_arm")
if _btn:
    st.session_state.vxn_armed = not st.session_state.vxn_armed
    if st.session_state.vxn_armed:
        st.audio(_vxn_beep(), format="wav", autoplay=True)   # confirmation chirp

if (st.session_state.vxn_armed and st.session_state.vxn_prev is not None
        and float(vxn_now) > st.session_state.vxn_prev + 0.05):
    st.audio(_vxn_beep(), format="wav", autoplay=True)        # VXN ticked UP
st.session_state.vxn_prev = float(vxn_now)
# ====================================================
    st.markdown("---")
    if vxn_now >= 30:
        st.error(f"### 🚨 PANIC ZONE (VXN: {vxn_now})")
        st.info("VXN is above 30. Capitulation territory. **If NQ flushes into major demand, look for LONG mean reversion.** Do not short here.")
    elif vxn_now >= 25:
        st.warning(f"### ⚠️ HIGH STRESS (VXN: {vxn_now})")
        st.info("VXN is elevated. NQ swings will be violent. Reduce size to 1 MNQ. Only take A+ setups.")
    elif vxn_now <= 15:
        st.success(f"### ✅ COMPLACENCY (VXN: {vxn_now})")
        st.info("VXN is very low. Market is grinding. Tight stops required. Watch out for sudden spikes.")
    else:
        st.markdown(f"### 🟢 NORMAL CHOP (VXN: {vxn_now})")
        st.info("Standard mean reversion rules apply. Follow your 20 MA / 200 MA pullback rules.")

    st.markdown("---")
    st.markdown("**🧠 How to use the Correlation:**")
    if corr_20d < -0.5:
        st.success(f"Correlation is **{corr_20d}**. VXN is a **RELIABLE** inverse signal right now. When VXN spikes, NQ drops.")
    else:
        st.warning(f"Correlation is **{corr_20d}**. VXN and NQ are decoupled. **Do not blindly trust VXN for direction.** Rely on price action.")

# ---- TECH SECTOR IMPACT CHECK (NEW!) ----
st.markdown("---")
st.markdown("### 🔍 Overnight & Morning Tech Impact")
st.caption("Did news affect NVDA, AAPL, MSFT, TSM, or Chips overnight?")

tech_col1, tech_col2 = st.columns(2)
with tech_col1: 
    st.metric("SOXX (Semiconductors)", f"${last(soxx_d)}", delta=get_delta(soxx_d))
with tech_col2: 
    st.metric("QQQ (Nasdaq 100)", f"${last(nq_d)}", delta=get_delta(nq_d))

# Filter for high-impact tech news
tech_keywords = ['nvda', 'amd', 'tsm', 'apple', 'microsoft', 'meta', 'google', 'amazon', 'ai', 'chip', 'semiconductor', 'earnings', 'tech']
tech_news = [item for item in fresh if any(k in item["Headline"].lower() for k in tech_keywords)][:3]

if tech_news:
    st.markdown("**📰 Top 3 Breaking Tech Headlines:**")
    for item in tech_news:
        st.markdown(f'<div class="compact-news"><a href="{item["Link"]}" target="_blank">🔹 {item["Headline"]}</a> <span class="ts">· {item["Time"]} EST</span></div>', unsafe_allow_html=True)
    
    # Simple logic: if SOXX is down significantly, warn about longs
    soxx_delta = get_delta(soxx_d)
    if soxx_delta < -2.0:
        st.error(f"⚠️ **Semiconductors are down {soxx_delta}% today.** Tech is under heavy pressure. Avoid Long mean reversion setups unless NQ is at major weekly demand.")
    elif soxx_delta > 2.0:
        st.success(f"✅ **Semiconductors are up {soxx_delta}% today.** Tech is leading. Favor Long setups on pullbacks.")
    else:
        st.info("ℹ️ Semiconductors are flat. Trade standard NQ price action.")
else:
    st.info("No major breaking tech news in the last 12 hours. Trade standard price action.")

# ---- MORNING CHECKLIST (SIDE-BY-SIDE) ----
st.markdown("---")
st.markdown("### 📋 Morning Routine & Trading Rules")
left_col, right_col = st.columns(2)

with left_col:
    st.markdown("""
    <div class="checklist-header">1. ⏰ Timing & Session Restrictions</div>
    <div class="checklist-item">🚫 No trading before 10:00 AM ET.</div>
    <div class="checklist-item">🚫 No Asia session trading (6:00 PM ET) at all.</div>
    <div class="checklist-header">2. 🧠 Pre-Market Macro & Emotional Check</div>
    <div class="checklist-item">🌍 Market context: Review overall micro and macro conditions.</div>
    <div class="checklist-item">📅 Economic calendar: Check for major news (CPI, PPI, NFP, FOMC, ISM, auctions).</div>
    <div class="checklist-item">📊 Bond market: Check how bonds are performing.</div>
    <div class="checklist-item">🧘 Emotional check (#9): Assess your headspace—are your emotions good or bad today?</div>
    <div class="checklist-header">3. ⚓ The 3-Step Pre-Market Anchor (Before 10:00 AM ET)</div>
    <div class="checklist-item">📏 Mark key daily moving averages: Daily 21 MA and 200 MA.</div>
    <div class="checklist-item">🗺️ Mark major zones: Top-down supply and demand levels.</div>
    <div class="checklist-item">🎯 Define bias: Set your allowed trade direction before the bell.</div>
    <div class="checklist-header">4. 💻 Platform & Chart Setup</div>
    <div class="checklist-item">📈 Charts up: 1-minute and 5-minute charts with 20 MA and DEMA.</div>
    <div class="checklist-item">🙈 Hide P&L: Keep live P&L and distractions completely hidden during execution.</div>
    <div class="checklist-item">🔒 Platform lockouts: Enforce automated hard lockouts on TopstepX.</div>
    """, unsafe_allow_html=True)

with right_col:
    st.markdown("""
    <div class="checklist-header">5. 💰 Risk, Sizing & Base-Hit Rules</div>
    <div class="checklist-item"><span class="good">🧠 Mindset: Base hits only. Prioritize clean, green days—even $150+ secures a green day.</span></div>
    <div class="checklist-item">📉 Contract size: 2 micros (tight control, minimal drawdown room).</div>
    <div class="checklist-item"><span class="highlight">🛑 Daily Loss Limit (DLL): $250 hard lockout.</span></div>
    <div class="checklist-item">🔢 Max trades: 2 trades per day max.</div>
    <div class="checklist-item">🎯 Standard bracket: 25-point stop loss / 40-point take profit (hard TP lockout active).</div>
    <div class="checklist-header">6. ✅ Allowed Setups (No Improvising)</div>
    <div class="checklist-item">🔻 Overbought shorts at high supply.</div>
    <div class="checklist-item">🔺 Oversold longs at strong demand.</div>
    <div class="checklist-item">🚀 Holding breakouts while DEMA stays valid.</div>
    <div class="checklist-item">📉 20 MA setup after 10:15 AM ET in whichever direction it breaks.</div>
    <div class="checklist-item"><span class="highlight">🚫 Banned: No mid-chart counter-trend scalping unless at major S/R.</span></div>
    <div class="checklist-header">7. 📝 Post-Trade</div>
    <div class="checklist-item">📸 Take a chart screenshot and log entry, exit, and setup for your 30-trade performance tracker.</div>
    """, unsafe_allow_html=True)
# ================= VXN LIVE SOUND ALERT =================
import yfinance as _yf

def _vxn_beep():
    import io, wave, struct, math
    rate, buf = 22050, io.BytesIO()
    w = wave.open(buf, "wb")
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(rate)
    def tone(freq, dur, vol=0.55):
        n = int(rate * dur)
        for i in range(n):
            env = min(1.0, i / 220, (n - i) / 440)
            w.writeframes(struct.pack("<h", int(vol * 32767 * env * math.sin(2 * math.pi * freq * i / rate))))
    tone(880, 0.12); tone(1175, 0.25)
    w.close()
    return buf.getvalue()

if "vxn_prev"  not in st.session_state: st.session_state.vxn_prev  = None
if "vxn_armed" not in st.session_state: st.session_state.vxn_armed = False

with st.sidebar:
    if st.button("🔕 Arm VXN sound" if not st.session_state.vxn_armed
                 else "🔔 VXN sound ON (click to mute)", key="vxn_arm"):
        st.session_state.vxn_armed = not st.session_state.vxn_armed
        if st.session_state.vxn_armed:
            st.audio(_vxn_beep(), format="wav", autoplay=True)

try:
    _live = float(_yf.download("^VXN", period="1d", interval="1m", progress=False)["Close"].iloc[-1])
except Exception:
    _live = None

if _live is not None:
    if (st.session_state.vxn_armed and st.session_state.vxn_prev is not None
            and _live > st.session_state.vxn_prev + 0.05):
        st.audio(_vxn_beep(), format="wav", autoplay=True)
    st.session_state.vxn_prev = _live
# =======================================================
