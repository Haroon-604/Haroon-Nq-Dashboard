# -*- coding: utf-8 -*-
"""
NQ COMMAND · Haroon — v3.6 "TRUE TAPE + VOICE CO-PILOT + GEX"
Streamlit entry point: app.py

v3.6 adds DEALER GAMMA EXPOSURE (GEX):
  * FlashAlpha API fetches QQQ gamma levels (5min cache to protect free tier).
  * Levels auto-convert to NQ futures space via spot ratio.
  * Dashed lines drawn on chart: CALL WALL (resist), PUT WALL (support), GAMMA FLIP (0-GEX).
  * GEX card shows regime + actionable read aligned with your rulebook.
  * Voice co-pilot speaks regime flips.
  * Verdict trace chip shows GEX status.
  * Graceful fallback: if API down or no key, dashboard continues with labelled offline note.

v3.5 adds the VOICE CO-PILOT (browser-native, no installs, no API key):
  * Event-driven spoken callouts: tier flips, news lockout start/clear,
    10:00 guard lift, calendar prints (actual vs forecast), bullets spent,
    DLL/DTP band crossings and locks, squeeze risk. Priority queue +
    cooldown so it co-pilots, never chatters.
  * Reads the AI News Decoder aloud (toggle). Manual DESK READ + TEST.
  * Two-way: push-to-talk ASK (Chrome/Edge SpeechRecognition) answers
    status / DLL / DTP / bullets / next release / lockout / desk read / mute.
  * Permanent control rail: voice on/off, voice picker, rate, volume, pitch,
    verbosity, cooldown, read-AI toggle, arm/test/desk/ask/clear + callout log.
  * Top-bar 🔊 mutes pings AND voice in one action. Browser autoplay rule:
    voice arms on first click (or the ⚡ ARM button) — pill shows the state.
  * Graceful: unsupported browser → labelled N/A, everything else still works.

v3.4: Intermarket regime paragraph COMPUTED live every poll (timestamp +
evidence chips), falls back to labelled sim text only when feed is down.
Session Feed in live mode shows only real items (quote, FF calendar, wire).

v3.3: NEWS DECODER — Forex Factory calendar JSON (180s cache), actual vs
forecast tags, AI read once per print (OPENAI_API_KEY in
.streamlit/secrets.toml — optional), hard NEWS LOCKOUT ±10 min in verdict.

v3.2: TRUE TAPE — live Yahoo v8 intermarket (ES/GC/CL/BTC + VXN/DXY/10Y),
computed ρ60d, LIVE/SIM badges, never an unlabelled fake price.
"""

import email.utils
import hashlib
import json
import os
import re
import time
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from concurrent.futures import ThreadPoolExecutor

import streamlit as st
import streamlit.components.v1 as components

# ---------- FlashAlpha Gamma Panel ----------
FA_BASE = "https://lab.flashalpha.com"

@st.cache_data(ttl=600, show_spinner=False)
def get_flashalpha(symbol: str = "SPY"):
    api_key = st.secrets.get("FLASHALPHA_API_KEY") if hasattr(st, "secrets") else None
    if not api_key:
        return None
    try:
        url = f"{FA_BASE}/v1/stock/{symbol}/summary"
        req = urllib.request.Request(url, headers={"X-Api-Key": api_key})
        with urllib.request.urlopen(req, timeout=8) as resp:
            if resp.getcode() == 429:
                st.warning("⚠️ FlashAlpha quota used up — resets 00:00 UTC.")
                return None
            return json.loads(resp.read().decode())
    except Exception as e:
        st.warning(f"FlashAlpha fetch failed: {e}")
        return None

def render_gamma_panel():
    data = get_flashalpha("SPY")
    if not data:
        st.info("FlashAlpha panel offline — check Secrets / quota.")
        return
    exp = data.get("exposure", {})
    regime = exp.get("regime", "unknown")
    icon = {"positive_gamma": "🟢", "negative_gamma": "🔴"}.get(regime, "⚪")

    st.subheader(f"{icon} SPY Gamma Regime (FlashAlpha)")
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Net GEX", f"${exp.get('net_gex', 0)/1e9:,.2f}B")
    c2.metric("Gamma Flip", exp.get("gamma_flip") or exp.get("gamma_flip_status", "n/a"))
    c3.metric("Call Wall", exp.get("call_wall"))
    c4.metric("Put Wall", exp.get("put_wall"))

    if regime == "positive_gamma":
        st.success("Positive gamma → dealers DAMP moves. Range-bound — green light for MR setups.")
    elif regime == "negative_gamma":
        st.error("Negative gamma → dealers AMPLIFY moves. Breakout-prone — skip MR or stay 1 MNQ.")
st.set_page_config(page_title="NQ COMMAND · Haroon", page_icon="📊",
                  layout="wide", initial_sidebar_state="collapsed")

st.markdown("""
<style>
  #MainMenu, footer, header {visibility:hidden; height:0 !important;}
  [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background:#05070d;}
  .block-container {padding:0 !important; max-width:100% !important;}
  iframe {display:block; width:100%; border:none;}
  [data-testid="stAppViewContainer"] ::-webkit-scrollbar {width:10px;}
  [data-testid="stAppViewContainer"] ::-webkit-scrollbar-track {background:#0a0f1c;}
  [data-testid="stAppViewContainer"] ::-webkit-scrollbar-thumb {
    background:linear-gradient(180deg,#27395c,#3a2a55); border-radius:6px;}
  div[data-testid="stVerticalBlock"] {background:#0a0f1c; border-bottom:1px solid #1d2a44;
    padding:10px 18px; gap:14px; align-items:flex-end;}
  label[data-testid="stWidgetLabel"] p {color:#8fa0bd !important; font-size:11px !important;
    letter-spacing:1.5px; text-transform:uppercase; font-family:monospace;}
  div[data-baseweb="select"] > div {background:#0e1526 !important; border-color:#27395c !important;
    color:#e9edf6 !important; font-family:monospace;}
  button[kind="secondary"] {background:#121b30 !important; border:1px solid #27395c !important;
    color:#39c6ff !important; font-family:monospace;}
  [data-testid="stCaptionContainer"] p {color:#5b6b8c !important; font-family:monospace;}
</style>
""", unsafe_allow_html=True)

WATCH = ["NVDA", "AAPL", "MSFT", "AMZN", "GOOGL", "META", "TSLA", "AVGO"]
UA = {"User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 "
                    "(KHTML, like Gecko) Chrome/126.0 Safari/537.36",
      "Accept": "*/*"}

BEAR_WORDS = ["fall", "drop", "slump", "cut", "miss", "warn", "probe", "antitrust",
              "lawsuit", "downgrade", "selloff", "sell-off", "fear", "recall", "layoff",
              "ban", "curb", "tumble", "sink", "slide", "plunge", "loss", "delay",
              "halt", "investigation", "tariff", "weak", "slow", "scrutiny", "fine"]
BULL_WORDS = ["rise", "jump", "beat", "rally", "surge", "upgrade", "record", "boost",
              "gain", "buy", "expand", "launch", "win", "approval", "soar", "climb",
              "rebound", "growth", "profit", "deal", "partner", "breakthrough", "strong",
              "raise", "bull", "optimis", "outperform"]
HIGH_WORDS = ["earnings", "guidance", "antitrust", "fed", "ban", "lawsuit", "downgrade",
              "upgrade", "forecast", "recall", "merger", "acqui", "ceo", "layoff"]


def _chart(sym: str, interval: str, rng: str):
    url = ("https://query1.finance.yahoo.com/v8/finance/chart/"
           + urllib.parse.quote(sym)
           + f"?interval={interval}&range={rng}&includePrePost=true")
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=9) as r:
        d = json.load(r)
    res = d["chart"]["result"][0]
    ts = res.get("timestamp") or []
    q = res["indicators"]["quote"][0]
    out = []
    for i, t in enumerate(ts):
        o, h, l, c = q["open"][i], q["high"][i], q["low"][i], q["close"][i]
        if None in (o, h, l, c):
            continue
        out.append({"t": int(t), "o": round(o, 2), "h": round(h, 2),
                    "l": round(l, 2), "c": round(c, 2), "v": int(q["volume"][i] or 0)})
    meta = res.get("meta", {})
    price = meta.get("regularMarketPrice") or (out[-1]["c"] if out else None)
    return {"ok": True, "sym": sym, "candles": out, "price": price,
            "prev": meta.get("chartPreviousClose"), "err": None}


def _quote(sym: str):
    r = _chart(sym, "1d", "5d")
    cs = r["candles"]
    if len(cs) >= 2:
        last, prev = cs[-1]["c"], cs[-2]["c"]
        r["chg"] = round((last - prev) / prev * 100, 2) if prev else 0.0
        r["last"] = last
    else:
        r["chg"], r["last"] = 0.0, r["price"]
    return r


def _dkey(t: int) -> str:
    """Trade-date key (ET). Evening futures opens (>=17:00 ET) belong to the
    next trade date; this also snaps BTC's 00:00-UTC bars onto the same grid."""
    lt = time.gmtime(t - 18000)
    if lt.tm_hour >= 17:
        return time.strftime("%Y-%m-%d", time.gmtime(t - 18000 + 86400))
    return time.strftime("%Y-%m-%d", lt)


def _im(sym: str):
    """3mo daily quote + date->close map for real correlation math."""
    r = _chart(sym, "1d", "3mo")
    cs = r["candles"]
    if len(cs) >= 2 and cs[-2]["c"]:
        r["last"] = cs[-1]["c"]
        r["chg"] = round((cs[-1]["c"] - cs[-2]["c"]) / cs[-2]["c"] * 100, 2)
    else:
        r["last"], r["chg"] = r["price"], 0.0
    r["map"] = {_dkey(c["t"]): c["c"] for c in cs}
    return r


def _rho(a: dict, b: dict):
    """Pearson correlation of daily returns over shared trade dates (~60d)."""
    ks = sorted(set(a) & set(b))[-61:]
    if len(ks) < 22:
        return None
    xa, xb = [], []
    for i in range(1, len(ks)):
        p0, p1, q0, q1 = a[ks[i - 1]], a[ks[i]], b[ks[i - 1]], b[ks[i]]
        if p0 and q0:
            xa.append((p1 - p0) / p0)
            xb.append((q1 - q0) / q0)
    n = len(xa)
    if n < 20:
        return None
    ma, mb = sum(xa) / n, sum(xb) / n
    va = sum((x - ma) ** 2 for x in xa)
    vb = sum((x - mb) ** 2 for x in xb)
    if va <= 0 or vb <= 0:
        return None
    cv = sum((xa[i] - ma) * (xb[i] - mb) for i in range(n))
    return round(cv / (va * vb) ** 0.5, 2)


def _tag(title: str):
    low = title.lower()
    b = sum(1 for w in BEAR_WORDS if w in low)
    u = sum(1 for w in BULL_WORDS if w in low)
    score = u - b
    sent = "bull" if score > 0 else "bear" if score < 0 else "neut"
    strength = min(3, abs(score)) or 1
    imp = "high" if (strength >= 2 or any(w in low for w in HIGH_WORDS)) else (
        "med" if score != 0 else "low")
    return sent, strength, imp


def _rss(url: str, default_src: str, tickers: list, strip_source: bool):
    req = urllib.request.Request(url, headers=UA)
    with urllib.request.urlopen(req, timeout=9) as r:
        raw = r.read()
    root = ET.fromstring(raw)
    out = []
    for it in list(root.iter("item"))[:6]:
        title = (it.findtext("title") or "").strip()
        link = (it.findtext("link") or "").strip()
        if not title:
            continue
        src = (it.findtext("source") or "").strip() or default_src
        if strip_source and " - " in title:
            head, _, tail = title.rpartition(" - ")
            if head and len(tail) < 40:
                title = head
                src = (it.findtext("source") or tail).strip()
        try:
            ts = email.utils.parsedate_to_datetime(it.findtext("pubDate")).timestamp()
        except Exception:
            ts = time.time()
        sent, strength, imp = _tag(title)
        out.append({
            "id": hashlib.md5(title.lower().encode()).hexdigest()[:10],
            "ts": int(ts), "src": src.upper()[:24], "imp": imp, "sent": sent,
            "strength": strength, "tk": tickers, "hl": title, "link": link,
            "sum": "via " + src + " · auto-tagged " + sent.upper() +
                   " · tap headline to open the original article",
        })
    return out


@st.cache_data(ttl=180, show_spinner=False)
def build_news():
    jobs = []
    for w in WATCH:
        q = urllib.parse.quote(f"{w} stock when:2d")
        jobs.append((f"https://news.google.com/rss/search?q={q}&hl=en-US&gl=US&ceid=US:en",
                     "GOOGLE WIRE", [w], True))
    for q, tk in [("Nasdaq 100 futures when:2d", ["NQ"]),
                  ("semiconductor stocks when:2d", ["SEMIS"])]:
        jobs.append(("https://news.google.com/rss/search?q=" + urllib.parse.quote(q)
                     + "&hl=en-US&gl=US&ceid=US:en", "GOOGLE WIRE", tk, True))
    jobs.append(("https://www.cnbc.com/id/19854910/device/rss/rss.html",
                 "CNBC TECH", ["MKT"], False))
    merged, errs = {}, []
    with ThreadPoolExecutor(max_workers=10) as ex:
        futs = [ex.submit(_rss, u, s, t, strip) for (u, s, t, strip) in jobs]
        for f in futs:
            try:
                for item in f.result():
                    if item["id"] in merged:
                        old = merged[item["id"]]
                        old["tk"] = sorted(set(old["tk"]) | set(item["tk"]))
                        old["ts"] = max(old["ts"], item["ts"])
                    else:
                        merged[item["id"]] = item
            except Exception as e:  # noqa: BLE001
                errs.append(str(e)[:60])
    items = sorted(merged.values(), key=lambda x: -x["ts"])[:60]
    return {"ok": bool(items), "items": items, "ts": time.time(), "errs": errs[:4]}


# ===================== v3.3 NEWS DECODER (calendar + AI) =====================

FF_CAL = "https://nfs.faireconomy.media/ff_calendar_thisweek.json"


def _cal_num(s):
    if not s:
        return None
    s = str(s).strip().replace(",", "")
    mult = {"K": 1e3, "M": 1e6, "B": 1e9}
    try:
        if s and s[-1] in mult:
            return float(s[:-1]) * mult[s[-1]]
        return float(s.replace("%", ""))
    except ValueError:
        return None


def _cal_tag(e):
    a, f = _cal_num(e.get("actual")), _cal_num(e.get("forecast"))
    if a is None:
        return "PENDING"
    if f is None or f == 0:
        return "RELEASED"
    d = (a - f) / abs(f)
    return "IN LINE" if abs(d) < 0.10 else ("BEAT" if d > 0 else "MISS")


@st.cache_data(ttl=180, show_spinner=False)   # FF allows 2 pulls / 5 min — 180s is safe
def build_calendar():
    req = urllib.request.Request(FF_CAL, headers=UA)
    with urllib.request.urlopen(req, timeout=9) as r:
        raw = json.load(r)
    et = time.gmtime(time.time() - 18000)     # same EST convention as _dkey()
    today = time.strftime("%Y-%m-%d", et)
    events = []
    for e in raw:
        if e.get("country") != "USD" or e.get("impact") == "Holiday":
            continue
        d = e.get("date", "")
        if d[:10] != today:
            continue
        events.append({"min": int(d[11:13]) * 60 + int(d[14:16]), "date": d[:10],
                       "title": e.get("title", ""), "impact": e.get("impact", "Low"),
                       "actual": e.get("actual", ""), "forecast": e.get("forecast", ""),
                       "previous": e.get("previous", ""), "tag": _cal_tag(e)})
    events.sort(key=lambda x: x["min"])
    return {"ok": True, "today": today, "now": et.tm_hour * 60 + et.tm_min,
            "events": events, "ts": time.time()}


SYSTEM_CAL = (
    "You are NEWS DECODER inside NQ COMMAND, Haroon's NQ/MNQ futures dashboard "
    "(5m chart, 20/200 MA, mean-reversion-only regime). HARD RULES override everything: "
    "no entries before 10:00 ET; max 2 trades/day; $500 daily loss limit; $750 daily "
    "profit stop; 1 MNQ if structural stop > 25 pts; high-impact releases = stand aside "
    "+/-10 min. Input: released US data (actual/forecast/previous), pending events, "
    "delayed macro (VXN, DXY, 10Y). Reply in max 6 short lines: 1) what the data says "
    "(inflation/growth/labor; flag prior revisions - a beat driven by revisions is not a "
    "real surprise), 2) likely 10Y/DXY/VXN reaction, 3) NQ read + chop risk (his prices "
    "are delayed 10-15m), 4) rule-based action; if a release lands at 10:00 say 'let the "
    "first 5m candle close'; flag holiday-thin liquidity when relevant. If everything is "
    "in line: 'no edge from the print itself'. Context only - NEVER give entry signals."
)


def _llm(messages):
    key = None
    try:
        key = st.secrets.get("OPENAI_API_KEY")
    except Exception:
        pass
    key = key or os.environ.get("OPENAI_API_KEY")
    if not key:
        return None
    body = json.dumps({"model": "gpt-4o-mini", "temperature": 0.2,
                       "max_tokens": 220, "messages": messages}).encode()
    req = urllib.request.Request(
        "https://api.openai.com/v1/chat/completions", data=body,
        headers={**UA, "Authorization": "Bearer " + key,
                 "Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=20) as r:
        return json.load(r)["choices"][0]["message"]["content"].strip()


def calendar_ai(cal, payload):
    try:
        evs = [e for e in (cal.get("events") or []) if e.get("actual")]
        if not evs:
            return None
        sig = cal.get("today", "") + "|" + "|".join(
            e["title"] + ":" + e["actual"] for e in evs)
        store = st.session_state.setdefault("_calai", {})
        if sig in store:                      # fires ONCE per print, not per poll
            return store[sig]
        macro = {}
        for k in ("vxn", "dxy", "y10"):
            q = payload.get(k) or {}
            if q.get("ok"):
                macro[k] = {"last": q.get("last"), "chg_pct": q.get("chg")}
        n = cal.get("now", 0)
        ctx = {"released": evs,
               "pending_today": [e for e in cal["events"] if not e.get("actual")],
               "macro_delayed_10_15m": macro,
               "session_clock_et": f"{n // 60:02d}:{n % 60:02d}"}
        txt = _llm([{"role": "system", "content": SYSTEM_CAL},
                    {"role": "user", "content": json.dumps(ctx)}])
        if txt:
            store[sig] = txt
        return txt
    except Exception:
        return None

# =================== end v3.3 NEWS DECODER ===================


# ===================== v3.6 GEX (dealer gamma) =====================
def _fa_key():
    try:
        k = st.secrets.get("FLASHALPHA_KEY")
    except Exception:
        k = None
    return k or os.environ.get("FLASHALPHA_KEY")


@st.cache_data(ttl=300, show_spinner=False)   # walls move slowly; 5min protects free-tier quota
def build_gex(symbol: str = "QQQ"):
    key = _fa_key()
    if not key:
        return {"ok": False, "err": "no FLASHALPHA_KEY in secrets"}
    req = urllib.request.Request(
        "https://lab.flashalpha.com/v1/stock/" + symbol + "/summary",
        headers={**UA, "X-Api-Key": key})
    with urllib.request.urlopen(req, timeout=9) as r:
        d = json.load(r)
    src = d.get("data", d) if isinstance(d, dict) else {}
    if not isinstance(src, dict):
        src = {}

    def g(*names):
        for n in names:
            v = src.get(n)
            if v is None and isinstance(src.get("levels"), dict):
                v = src["levels"].get(n)
            if v is not None:
                return v
        return None

    return {"ok": True, "sym": symbol, "ts": time.time(),
            "regime": g("gamma_regime", "regime", "net_gex_label"),
            "net_gex": g("net_gex", "gex"),
            "flip": g("gamma_flip", "zero_gamma", "gamma_flip_level"),
            "call_wall": g("call_wall", "call_resistance"),
            "put_wall": g("put_wall", "put_support"),
            "spot": g("spot", "price", "last"),
            "keys": sorted(src.keys())[:24]}
# =================== end v3.6 GEX ===================


@st.cache_data(ttl=20, show_spinner=False)
def build_payload(contract: str, poll: int):
    jobs = {
        "c5": lambda: _chart(contract, "5m", "5d"),
        "cD": lambda: _chart(contract, "1d", "6mo"),
        "vxn": lambda: _im("^VXN"),
        "dxy": lambda: _im("DX-Y.NYB"),
        "y10": lambda: _im("^TNX"),
        "es": lambda: _im("ES=F"),
        "gc": lambda: _im("GC=F"),
        "cl": lambda: _im("CL=F"),
        "btc": lambda: _im("BTC-USD"),
        "cal": build_calendar,
        "gex": lambda: build_gex("QQQ"),
        "qqq": lambda: _quote("QQQ"),
    }
    for w in WATCH:
        jobs["w_" + w] = lambda w=w: _quote(w)
    payload, errs = {"ts": time.time(), "contract": contract, "poll": poll}, []
    with ThreadPoolExecutor(max_workers=8) as ex:
        futs = {k: ex.submit(fn) for k, fn in jobs.items()}
        for k, f in futs.items():
            try:
                payload[k] = f.result()
            except Exception as e:  # noqa: BLE001
                payload[k] = {"ok": False, "err": str(e)[:90]}
                errs.append(k)
    y = payload.get("y10", {})
    if y.get("ok") and y.get("last") and y["last"] > 20:
        y["last"] = round(y["last"] / 10.0, 3)
    nq_map = {}
    if payload.get("cD", {}).get("ok"):
        nq_map = {_dkey(c["t"]): c["c"] for c in payload["cD"].get("candles", [])}
    corr = {}
    for k, lab in (("es", "ES"), ("vxn", "VXN"), ("dxy", "DXY"), ("y10", "10Y"),
                   ("gc", "GC"), ("cl", "CL"), ("btc", "BTC")):
        q = payload.get(k, {})
        if isinstance(q, dict):
            if q.get("ok") and nq_map:
                r = _rho(nq_map, q.get("map", {}))
                if r is not None:
                    corr[lab] = r
            q.pop("map", None)
    payload["imcorr"] = corr
    gx = payload.get("gex") if isinstance(payload.get("gex"), dict) else {}
    qqq = payload.get("qqq") if isinstance(payload.get("qqq"), dict) else {}
    c5 = payload.get("c5") if isinstance(payload.get("c5"), dict) else {}
    nqpx = c5.get("price")
    spot = gx.get("spot") or (qqq.get("last") if qqq.get("ok") else None)
    if gx.get("ok") and nqpx and spot:
        ratio = nqpx / float(spot)
        for k in ("flip", "call_wall", "put_wall"):
            if gx.get(k) is not None:
                gx[k + "_nq"] = round(float(gx[k]) * ratio, 2)
        gx["ratio"] = round(ratio, 4)
    payload["gex"] = gx
    payload["news"] = build_news()
    payload["errs"] = errs
    payload["ok"] = bool(payload.get("c5", {}).get("ok")
                         and payload["c5"].get("candles"))
    return payload


with st.container():
    c1, c2, c3, c4 = st.columns([2, 2, 2, 3])
    contract = c1.selectbox("Contract", ["NQ=F", "MNQ=F", "^NDX"], index=0)
    poll = c2.selectbox("Poll every", [15, 30, 60, 120], index=1,
                        format_func=lambda s: f"{s}s")
    if c3.button("⟳ Refresh feed + wire"):
        build_payload.clear()
        build_news.clear()
        build_gex.clear()
    c4.caption("Prices: Yahoo delayed ~10–15m · ρ = 60d · Wire: RSS 180s · Cal: FF 180s · GEX: FlashAlpha 300s · Regime: live · Co-pilot: browser TTS")

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NQ COMMAND · Haroon — True Tape + Voice Co-Pilot + GEX</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg0:#05070d; --bg1:#0a0f1c; --panel:#0e1526; --panel2:#121b30; --line:#1d2a44; --line2:#27395c;
  --ink:#e9edf6; --mut:#8fa0bd; --dim:#5b6b8c;
  --bull:#3ddc84; --bear:#ff5470; --amber:#ffb020; --orange:#ff8a3d; --cyan:#39c6ff; --mag:#e455f7; --lime:#b8f04a; --gold:#f5d76e;
  --disp:'Space Grotesk',system-ui,sans-serif; --mono:'IBM Plex Mono',ui-monospace,monospace;
}
*{margin:0;padding:0;box-sizing:border-box}
html{scroll-behavior:smooth}
body{background:var(--bg0);color:var(--ink);font-family:var(--disp);font-size:15px;line-height:1.5;overflow-x:hidden;min-height:100vh}
::selection{background:rgba(228,85,247,.35)}
*{scrollbar-width:thin;scrollbar-color:var(--line2) var(--bg1)}
*::-webkit-scrollbar{width:10px;height:10px}
*::-webkit-scrollbar-track{background:var(--bg1)}
*::-webkit-scrollbar-thumb{background:linear-gradient(180deg,var(--line2),#3a2a55);border-radius:6px;border:2px solid var(--bg1)}
*::-webkit-scrollbar-thumb:hover{background:linear-gradient(180deg,var(--cyan),var(--mag))}
.bg{position:fixed;inset:0;z-index:-2;background:
  radial-gradient(900px 500px at 12% -5%,rgba(57,198,255,.10),transparent 60%),
  radial-gradient(800px 520px at 88% 8%,rgba(228,85,247,.10),transparent 60%),
  radial-gradient(1000px 700px at 50% 110%,rgba(61,220,132,.06),transparent 60%),
  linear-gradient(180deg,var(--bg0),var(--bg1) 40%,var(--bg0))}
.bg::after{content:"";position:absolute;inset:-50%;background:
  radial-gradient(600px 400px at 30% 30%,rgba(228,85,247,.05),transparent 60%),
  radial-gradient(700px 500px at 70% 60%,rgba(57,198,255,.05),transparent 60%);
  animation:drift 26s ease-in-out infinite alternate}
@keyframes drift{from{transform:translate(-2%,-1%) rotate(0deg)}to{transform:translate(2%,2%) rotate(3deg)}}
.grain{position:fixed;inset:0;z-index:-1;opacity:.05;pointer-events:none;
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23n)' opacity='0.6'/%3E%3C/svg%3E")}
.topbar{position:fixed;top:0;left:0;right:0;z-index:50;display:flex;align-items:center;gap:14px;flex-wrap:wrap;
  padding:10px 20px;background:rgba(8,12,22,.86);backdrop-filter:blur(14px);border-bottom:1px solid var(--line)}
.logo{display:flex;align-items:center;gap:10px;font-weight:700;font-size:17px;letter-spacing:.4px}
.logo svg{filter:drop-shadow(0 0 8px rgba(61,220,132,.5))}
.logo small{color:var(--mut);font-weight:500;font-size:12px;letter-spacing:1.5px}
.pill{font-family:var(--mono);font-size:12px;padding:5px 12px;border-radius:999px;border:1px solid var(--line2);color:var(--mut);white-space:nowrap}
.pill.live{color:var(--bull);border-color:rgba(61,220,132,.4);background:rgba(61,220,132,.08);box-shadow:0 0 14px rgba(61,220,132,.15)}
.pill.warn{color:var(--amber);border-color:rgba(255,176,32,.4);background:rgba(255,176,32,.08)}
.pill.lock{color:var(--bear);border-color:rgba(255,84,112,.4);background:rgba(255,84,112,.08)}
.pill.data{color:var(--mag);border-color:rgba(228,85,247,.4);background:rgba(228,85,247,.08)}
.clock{font-family:var(--mono);font-size:14px;color:var(--cyan);text-shadow:0 0 12px rgba(57,198,255,.4)}
.spacer{flex:1}
.btn{font-family:var(--disp);font-weight:600;font-size:13px;color:var(--ink);background:var(--panel2);
  border:1px solid var(--line2);border-radius:10px;padding:8px 14px;cursor:pointer;transition:all .18s;display:inline-flex;align-items:center;gap:7px}
.btn:hover{border-color:var(--cyan);box-shadow:0 0 16px rgba(57,198,255,.25);transform:translateY(-1px)}
.btn:active{transform:translateY(0)}
.btn.primary{background:linear-gradient(120deg,rgba(57,198,255,.2),rgba(228,85,247,.2));border-color:rgba(57,198,255,.5)}
.btn.icon{padding:8px 11px}
.btn.mic-on{border-color:var(--mag);color:var(--mag);box-shadow:0 0 16px rgba(228,85,247,.4);animation:micpulse 1s infinite}
@keyframes micpulse{0%,100%{box-shadow:0 0 8px rgba(228,85,247,.3)}50%{box-shadow:0 0 20px rgba(228,85,247,.6)}}
.btn:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--cyan);outline-offset:2px}
.wrap{max-width:1560px;margin:0 auto;padding:86px 20px 40px}
.verdict{border-radius:16px;padding:20px 24px;margin-bottom:18px;border:1px solid;position:relative;overflow:hidden;animation:rise .6s cubic-bezier(.2,.8,.2,1) both}
.verdict::before{content:"";position:absolute;inset:0;opacity:.14;background:radial-gradient(600px 200px at 20% 0%,currentColor,transparent 70%);pointer-events:none}
.verdict .vhead{display:flex;align-items:center;gap:12px;flex-wrap:wrap}
.verdict .vicon{font-size:26px;filter:drop-shadow(0 0 10px currentColor)}
.verdict h2{font-size:21px;font-weight:700;letter-spacing:.3px}
.verdict .vtag{font-family:var(--mono);font-size:11px;padding:3px 10px;border-radius:999px;border:1px solid currentColor;opacity:.9}
.verdict p{margin-top:8px;color:var(--ink);max-width:1050px;font-size:14.5px}
.verdict .policies{display:flex;gap:10px;flex-wrap:wrap;margin-top:12px}
.pol{font-family:var(--mono);font-size:12px;padding:6px 12px;border-radius:8px;background:rgba(5,8,14,.55);border:1px solid var(--line2)}
.pol b{letter-spacing:1px}
.ladder{display:flex;gap:6px;margin-top:12px;flex-wrap:wrap}
.lad{font-family:var(--mono);font-size:10.5px;padding:5px 10px;border-radius:8px;border:1px solid var(--line2);color:var(--dim);transition:all .25s}
.lad.on{color:#05070d;font-weight:700;box-shadow:0 0 16px -2px currentColor}
.trace{display:flex;gap:8px;flex-wrap:wrap;margin-top:12px}
.tr{font-family:var(--mono);font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid}
.tr.ok{color:var(--bull);border-color:rgba(61,220,132,.35);background:rgba(61,220,132,.07)}
.tr.warn{color:var(--amber);border-color:rgba(255,176,32,.35);background:rgba(255,176,32,.07)}
.tr.block{color:var(--bear);border-color:rgba(255,84,112,.35);background:rgba(255,84,112,.07)}
.tr.info{color:var(--cyan);border-color:rgba(57,198,255,.35);background:rgba(57,198,255,.07)}
.playbook{margin-top:12px;display:grid;gap:6px}
.playbook li{list-style:none;font-size:13.5px;color:var(--mut);padding-left:20px;position:relative}
.playbook li::before{content:"▸";position:absolute;left:4px;color:currentColor}
.playbook li b{color:var(--ink)}
.grid{display:grid;grid-template-columns:1fr 330px;gap:18px;align-items:start}
.card{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);border-radius:16px;padding:16px;animation:rise .6s cubic-bezier(.2,.8,.2,1) both}
.card h3{font-size:13px;letter-spacing:2px;color:var(--mut);font-weight:600;text-transform:uppercase;display:flex;align-items:center;gap:8px;margin-bottom:12px;flex-wrap:wrap}
.card h3 .dot{width:7px;height:7px;border-radius:50%;background:var(--cyan);box-shadow:0 0 8px var(--cyan)}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.d1{animation-delay:.05s}.d2{animation-delay:.12s}.d3{animation-delay:.2s}.d4{animation-delay:.28s}.d5{animation-delay:.36s}
.tabs{display:flex;gap:6px;margin-bottom:14px;flex-wrap:wrap}
.tab{font-family:var(--disp);font-weight:600;font-size:13.5px;color:var(--mut);background:transparent;border:1px solid transparent;border-radius:10px;padding:8px 16px;cursor:pointer;transition:all .18s}
.tab:hover{color:var(--ink)}
.tab.on{color:var(--ink);background:var(--panel2);border-color:var(--line2);box-shadow:inset 0 -2px 0 var(--cyan)}
.tiles{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin-bottom:14px}
.tile{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px;position:relative;overflow:hidden;transition:border-color .2s}
.tile:hover{border-color:var(--line2)}
.tile .sym{font-family:var(--mono);font-size:11px;color:var(--mut);letter-spacing:1px}
.tile .val{font-family:var(--mono);font-size:22px;font-weight:600;margin:2px 0}
.tile .chg{font-family:var(--mono);font-size:12px}
.tile canvas{width:100%;height:44px;display:block;margin-top:6px}
.up{color:var(--bull)}.dn{color:var(--bear)}.fl{color:var(--mut)}
.chartwrap{position:relative;height:430px;border-radius:12px;overflow:hidden;background:#070b14;border:1px solid var(--line)}
.chartwrap canvas{display:block;width:100%;height:100%;cursor:crosshair}
.legend{display:flex;gap:14px;flex-wrap:wrap;margin-top:10px;font-family:var(--mono);font-size:11.5px;color:var(--mut)}
.legend i{display:inline-block;width:14px;height:3px;border-radius:2px;margin-right:6px;vertical-align:middle}
.tip{position:absolute;pointer-events:none;background:rgba(8,12,22,.94);border:1px solid var(--line2);border-radius:8px;padding:8px 10px;font-family:var(--mono);font-size:11px;color:var(--ink);display:none;z-index:5;white-space:nowrap;box-shadow:0 6px 20px rgba(0,0,0,.5)}
.livebadge{font-family:var(--mono);font-size:10px;padding:3px 9px;border-radius:6px;border:1px solid var(--bull);color:var(--bull);display:inline-flex;align-items:center;gap:6px;margin-left:10px}
.livebadge i{width:6px;height:6px;border-radius:50%;background:var(--bull);animation:blink 1s infinite}
.livebadge.paused{border-color:var(--amber);color:var(--amber)}
.livebadge.paused i{background:var(--amber);animation:none}
@keyframes blink{0%,100%{opacity:1}50%{opacity:.2}}
.cd{font-family:var(--mono);font-size:11px;color:var(--mut);margin-left:auto}
.cd b{color:var(--cyan)}
.gaugebox{display:flex;flex-direction:column;align-items:center}
#needle{transition:transform .9s cubic-bezier(.2,.8,.2,1);transform-box:view-box;transform-origin:110px 110px}
.gval{font-family:var(--mono);font-size:30px;font-weight:600;text-align:center}
.gdelta{font-family:var(--mono);font-size:13px;text-align:center}
.gzones{display:flex;gap:6px;flex-wrap:wrap;justify-content:center;margin-top:10px;font-family:var(--mono);font-size:10px;color:var(--mut)}
.gzones span{padding:3px 8px;border-radius:6px;border:1px solid var(--line)}
.rail{position:sticky;top:86px;display:flex;flex-direction:column;gap:14px;max-height:calc(100vh - 100px);overflow-y:auto;padding-right:4px}
.ctl{display:flex;flex-direction:column;gap:6px;margin-bottom:12px}
.ctl label{font-size:12px;color:var(--mut);font-weight:600;letter-spacing:.5px;display:flex;justify-content:space-between}
.ctl label output{font-family:var(--mono);color:var(--cyan)}
select,input[type=number]{font-family:var(--mono);font-size:13px;color:var(--ink);background:var(--bg1);border:1px solid var(--line2);border-radius:8px;padding:8px 10px;width:100%}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:6px;border-radius:4px;background:linear-gradient(90deg,var(--bull),var(--amber) 45%,var(--bear) 70%,var(--mag));outline:none;cursor:pointer}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:var(--ink);border:3px solid var(--cyan);box-shadow:0 0 10px rgba(57,198,255,.6);cursor:grab}
input[type=range]::-moz-range-thumb{width:16px;height:16px;border:3px solid var(--cyan);cursor:grab}
.toggle{display:flex;align-items:center;justify-content:space-between;gap:10px;padding:7px 0;border-bottom:1px dashed var(--line)}
.toggle:last-child{border-bottom:none}
.toggle span{font-size:13px;color:var(--ink)}
.sw{position:relative;width:42px;height:22px;flex:none;cursor:pointer}
.sw input{opacity:0;width:0;height:0}
.sw i{position:absolute;inset:0;border-radius:999px;background:var(--bg1);border:1px solid var(--line2);transition:all .2s}
.sw i::after{content:"";position:absolute;top:2px;left:2px;width:16px;height:16px;border-radius:50%;background:var(--dim);transition:all .2s}
.sw input:checked+i{background:rgba(61,220,132,.2);border-color:var(--bull)}
.sw input:checked+i::after{left:22px;background:var(--bull);box-shadow:0 0 8px var(--bull)}
.scen{display:grid;grid-template-columns:1fr 1fr;gap:6px}
.scen button{font-family:var(--mono);font-size:11px;padding:8px 6px;border-radius:8px;border:1px solid var(--line2);background:var(--bg1);color:var(--mut);cursor:pointer;transition:all .15s}
.scen button:hover{color:var(--ink);border-color:var(--cyan)}
.scen button.on{color:var(--ink);border-color:var(--mag);background:rgba(228,85,247,.12);box-shadow:0 0 12px rgba(228,85,247,.2)}
.step{display:flex;gap:6px;align-items:center}
.step button{width:32px;height:32px;flex:none;border-radius:8px;border:1px solid var(--line2);background:var(--bg1);color:var(--cyan);font-size:16px;cursor:pointer;transition:all .15s}
.step button:hover{border-color:var(--cyan);box-shadow:0 0 10px rgba(57,198,255,.3)}
.step input{text-align:center}
.row{display:flex;gap:8px;flex-wrap:wrap}
.row .btn{flex:1;justify-content:center;font-size:12px;padding:8px 8px}
.bullets{display:flex;gap:8px;margin:8px 0}
.bullet{flex:1;font-family:var(--mono);font-size:12px;padding:9px;border-radius:8px;border:1px solid var(--bull);background:rgba(61,220,132,.08);color:var(--bull);cursor:pointer;text-align:center;transition:all .2s}
.bullet.used{border-color:var(--line2);background:var(--bg1);color:var(--dim);text-decoration:line-through}
.meter{height:10px;border-radius:6px;background:var(--bg1);border:1px solid var(--line);overflow:hidden;margin:4px 0 10px}
.meter i{display:block;height:100%;width:0;transition:width .4s}
.meter.dll i{background:linear-gradient(90deg,var(--amber),var(--bear))}
.meter.dtp i{background:linear-gradient(90deg,var(--bull),var(--lime))}
.mlabel{font-family:var(--mono);font-size:11px;color:var(--mut);display:flex;justify-content:space-between;align-items:center}
.newsctl{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
.chip{font-family:var(--mono);font-size:11px;padding:6px 12px;border-radius:999px;border:1px solid var(--line2);background:var(--bg1);color:var(--mut);cursor:pointer;transition:all .15s}
.chip.on{color:var(--ink);border-color:var(--cyan);background:rgba(57,198,255,.1)}
.newsctl input[type=text]{font-family:var(--mono);font-size:12px;background:var(--bg1);border:1px solid var(--line2);border-radius:8px;padding:7px 12px;color:var(--ink);flex:1;min-width:160px}
.newsctl select{width:auto;min-width:130px}
.newslist{display:flex;flex-direction:column;gap:8px;max-height:520px;overflow-y:auto;padding-right:6px}
.news{display:grid;grid-template-columns:64px 1fr auto;gap:12px;align-items:center;background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:11px 14px;animation:rise .4s both}
.news .t{font-family:var(--mono);font-size:12px;color:var(--cyan)}
.news .txt{font-size:13.5px}
.news .txt small{display:block;color:var(--mut);font-size:11.5px;font-family:var(--mono)}
.imp{font-family:var(--mono);font-size:10px;padding:3px 9px;border-radius:6px;border:1px solid}
.imp.high{color:var(--bear);border-color:rgba(255,84,112,.4)}
.imp.med{color:var(--amber);border-color:rgba(255,176,32,.4)}
.imp.low{color:var(--dim);border-color:var(--line2)}
.imgrid{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.im{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:12px}
.im .sym{font-family:var(--mono);font-size:12px;color:var(--mut)}
.im .val{font-family:var(--mono);font-size:19px;font-weight:600}
.im .corr{margin-top:8px}
.im .corr .bar{height:6px;border-radius:4px;background:var(--bg1);overflow:hidden}
.im .corr .bar i{display:block;height:100%}
.im .corr small{font-family:var(--mono);font-size:10px;color:var(--dim)}
.regime{margin-top:14px;padding:14px 16px;border-radius:12px;border:1px solid rgba(57,198,255,.3);background:linear-gradient(120deg,rgba(57,198,255,.08),rgba(228,85,247,.08));font-size:14px}
.regime b{color:var(--cyan)}
.watch{display:grid;grid-template-columns:repeat(8,1fr);gap:8px;margin-bottom:14px}
.wchip{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:9px 8px;cursor:pointer;text-align:center;transition:all .15s}
.wchip:hover{border-color:var(--cyan);transform:translateY(-1px)}
.wchip.on{border-color:var(--mag);background:rgba(228,85,247,.12);box-shadow:0 0 12px rgba(228,85,247,.25)}
.wchip .tk{font-family:var(--mono);font-size:12px;font-weight:600}
.wchip .px{font-family:var(--mono);font-size:11px;color:var(--mut)}
.wchip .cg{font-family:var(--mono);font-size:11px}
.sentwrap{margin:4px 0 14px}
.sentbar{display:flex;height:12px;border-radius:7px;overflow:hidden;border:1px solid var(--line)}
.sentbar i{display:block;height:100%;transition:width .4s}
.sentbar .sb{background:linear-gradient(90deg,#2bbf72,var(--bull))}
.sentbar .sn{background:var(--line2)}
.sentbar .sr{background:linear-gradient(90deg,var(--bear),#d63b58)}
.sentlbl{display:flex;justify-content:space-between;font-family:var(--mono);font-size:11px;color:var(--mut);margin-top:5px}
.tlist{display:flex;flex-direction:column;gap:10px;max-height:560px;overflow-y:auto;padding-right:6px}
.tcard{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:13px 15px;animation:rise .4s both;transition:border-color .15s}
.tcard:hover{border-color:var(--line2)}
.tcard.fresh{border-left:3px solid var(--cyan)}
.tcard .th{display:flex;align-items:flex-start;gap:10px}
.tcard .tt{font-family:var(--mono);font-size:11px;color:var(--cyan);padding-top:2px;flex:none;min-width:52px}
.tcard .hl{font-size:14.5px;font-weight:600;flex:1}
.tcard .hl[data-link]:not([data-link=""]){cursor:pointer}
.tcard .hl[data-link]:not([data-link=""]):hover{color:var(--cyan);text-decoration:underline}
.tcard .hl .ext{font-size:11px;color:var(--dim);margin-left:6px}
.tcard .sum{color:var(--mut);font-size:12.5px;margin-top:4px}
.tcard .meta{display:flex;gap:6px;flex-wrap:wrap;margin-top:9px;align-items:center}
.tkchip{font-family:var(--mono);font-size:10px;padding:3px 8px;border-radius:6px;border:1px solid var(--line2);color:var(--cyan);cursor:pointer;background:var(--bg1)}
.tkchip:hover{border-color:var(--cyan)}
.src{font-family:var(--mono);font-size:10px;color:var(--dim);letter-spacing:.5px}
.pts{font-family:var(--mono);font-size:10px;padding:3px 8px;border-radius:6px;border:1px solid}
.pts.neg{color:var(--bear);border-color:rgba(255,84,112,.4)}
.pts.pos{color:var(--bull);border-color:rgba(61,220,132,.4)}
.pts.zero{color:var(--dim);border-color:var(--line2)}
.sbadge{font-family:var(--mono);font-size:10px;padding:3px 8px;border-radius:6px;border:1px solid}
.sbadge.bull{color:var(--bull);border-color:rgba(61,220,132,.4)}
.sbadge.bear{color:var(--bear);border-color:rgba(255,84,112,.4)}
.sbadge.neut{color:var(--mut);border-color:var(--line2)}
.star{background:none;border:none;font-size:16px;cursor:pointer;color:var(--dim);flex:none;padding:2px 4px;transition:all .15s}
.star:hover{transform:scale(1.2)}
.star.on{color:var(--gold);text-shadow:0 0 10px rgba(245,215,110,.6)}
.wtable{display:grid;gap:7px;margin-top:6px}
.wrow{display:grid;grid-template-columns:52px 44px 52px 1fr 62px;gap:10px;align-items:center;font-family:var(--mono);font-size:11.5px}
.wrow .bar{height:8px;border-radius:5px;background:var(--bg1);overflow:hidden}
.wrow .bar i{display:block;height:100%}
.wrow .pp{text-align:right}
.pipe{display:grid;gap:8px;font-size:12.5px;color:var(--mut)}
.pipe .st{display:flex;gap:9px;align-items:flex-start}
.pipe .n{font-family:var(--mono);font-size:10px;color:#05070d;background:var(--cyan);border-radius:5px;padding:2px 6px;flex:none;margin-top:1px}
.pipe .st.err .n{background:var(--bear)}
.pipe b{color:var(--ink)}
.feedlines{margin-top:10px;display:grid;gap:4px;font-family:var(--mono);font-size:11px}
.feedlines .ok{color:var(--bull)}.feedlines .bad{color:var(--bear)}
.wirestat{font-family:var(--mono);font-size:11px;padding:4px 10px;border-radius:6px;border:1px solid var(--bull);color:var(--bull)}
.wirestat.sim{border-color:var(--amber);color:var(--amber)}
.copwave{display:flex;gap:4px;align-items:flex-end;height:26px;margin:10px 0}
.copwave i{width:5px;height:6px;border-radius:3px;background:var(--line2);transition:background .2s}
.copwave.on i{background:linear-gradient(180deg,var(--cyan),var(--mag));animation:wave .7s ease-in-out infinite}
.copwave.on i:nth-child(2){animation-delay:.1s}.copwave.on i:nth-child(3){animation-delay:.2s}
.copwave.on i:nth-child(4){animation-delay:.3s}.copwave.on i:nth-child(5){animation-delay:.4s}
@keyframes wave{0%,100%{height:6px}50%{height:24px}}
.clog{display:flex;flex-direction:column;gap:6px;max-height:220px;overflow-y:auto;padding-right:6px;margin-top:6px}
.crow{display:grid;grid-template-columns:64px 1fr;gap:10px;font-family:var(--mono);font-size:11px;color:var(--mut);
  background:var(--bg1);border:1px solid var(--line);border-radius:8px;padding:7px 10px}
.crow span:first-child{color:var(--cyan)}
.crow.crit{border-color:rgba(255,84,112,.4);color:var(--ink)}
.crow.crit span:first-child{color:var(--bear)}
.crow.you{border-color:rgba(228,85,247,.4)}
.crow.you span:first-child{color:var(--mag)}
.why{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}
.why pre{font-family:var(--mono);font-size:12px;background:var(--bg1);border:1px solid var(--line);border-radius:10px;padding:14px;overflow-x:auto;color:var(--mut);line-height:1.7}
.why pre .bad{color:var(--bear)}.why pre .good{color:var(--bull)}.why pre .hl{color:var(--cyan)}
.why h4{font-size:13px;letter-spacing:1px;margin-bottom:8px}
.why ul{margin:10px 0 0 18px;color:var(--mut);font-size:13.5px;display:grid;gap:6px}
.why ul b{color:var(--ink)}
.toasts{position:fixed;bottom:20px;right:20px;z-index:100;display:flex;flex-direction:column;gap:8px}
.toast{background:rgba(10,15,28,.95);border:1px solid var(--cyan);border-radius:10px;padding:11px 16px;font-size:13px;box-shadow:0 8px 30px rgba(0,0,0,.5);display:flex;gap:12px;align-items:center;animation:rise .3s both}
.toast button{background:none;border:none;color:var(--cyan);font-weight:700;cursor:pointer;font-family:var(--disp)}
footer{margin-top:26px;color:var(--dim);font-size:12px;font-family:var(--mono);text-align:center}
@media(max-width:1100px){.grid{grid-template-columns:1fr}.rail{position:static;max-height:none;overflow:visible}
  .tiles,.imgrid{grid-template-columns:repeat(2,1fr)}.watch{grid-template-columns:repeat(4,1fr)}.why{grid-template-columns:1fr}.chartwrap{height:340px}}
@media(max-width:560px){.tiles,.imgrid{grid-template-columns:1fr}.watch{grid-template-columns:repeat(2,1fr)}
  .wrap{padding:120px 12px 30px}.verdict h2{font-size:17px}.wrow{grid-template-columns:44px 40px 46px 1fr 54px}}
@media(prefers-reduced-motion:reduce){*{animation:none!important;transition:none!important}}
</style>
</head>
<body>
<div class="bg"></div><div class="grain"></div>

<header class="topbar">
  <div class="logo">
    <svg width="26" height="26" viewBox="0 0 26 26"><rect x="3" y="8" width="5" height="12" rx="1" fill="#ff5470"/><line x1="5.5" y1="4" x2="5.5" y2="23" stroke="#ff5470" stroke-width="1.6"/><rect x="11" y="4" width="5" height="13" rx="1" fill="#3ddc84"/><line x1="13.5" y1="1" x2="13.5" y2="21" stroke="#3ddc84" stroke-width="1.6"/><rect x="19" y="10" width="5" height="9" rx="1" fill="#39c6ff"/><line x1="21.5" y1="6" x2="21.5" y2="23" stroke="#39c6ff" stroke-width="1.6"/></svg>
    NQ&nbsp;COMMAND <small>/ HAROON · v3.6 TRUE-TAPE + CO-PILOT + GEX</small>
  </div>
  <span class="pill" id="sessionPill">—</span>
  <span class="clock" id="clock">—</span>
  <span class="pill warn" id="livePill">CONNECTING…</span>
  <span class="pill" id="copilotPill">🎙 —</span>
  <span class="pill" id="autoPill">poll —</span>
  <div class="spacer"></div>
  <button class="btn icon" id="pauseBtn" title="Pause / resume sim tape (fallback only)">⏸</button>
  <button class="btn icon" id="soundBtn" title="Mute ALL sound (pings + voice)">🔊</button>
</header>

<div class="wrap">
  <section class="verdict" id="verdict" aria-live="polite"></section>

  <div class="tabs" role="tablist">
    <button class="tab on" data-tab="macro" role="tab">📊 Macro &amp; Charts</button>
    <button class="tab" data-tab="news" role="tab">📰 Live News</button>
    <button class="tab" data-tab="tech" role="tab">📡 Tech News -2</button>
    <button class="tab" data-tab="inter" role="tab">🌐 Intermarket Monitor</button>
  </div>

  <div class="grid">
    <main>
      <section id="tab-macro">
        <div class="tiles" id="tiles"></div>
        <div class="card d2">
          <h3><span class="dot"></span> <span id="symLabel">NQ=F</span> · <span id="tfLabel">5m</span>
            <span class="livebadge paused" id="liveBadge"><i></i>…</span>
            <span class="cd" id="barCd">next poll <b>—</b></span>
            <span style="font-family:var(--mono);font-size:11px" id="lastTag"></span></h3>
          <div class="chartwrap" id="chartWrap">
            <canvas id="nqChart"></canvas>
            <div class="tip" id="tip"></div>
          </div>
          <div class="legend">
            <span><i style="background:#e9edf6"></i>20 MA</span>
            <span><i style="background:#ff5470"></i>200 MA</span>
            <span><i style="background:#f5d76e"></i>VWAP</span>
            <span><i style="background:rgba(228,85,247,.5)"></i>Gap zone</span>
            <span><i style="background:#39c6ff"></i>Session open</span>
            <span><i style="background:#3ddc84"></i>Session low</span>
          </div>
        </div>

        <div class="why">
          <div class="card d3">
            <h4 style="color:var(--bear)">✕ WHY THE OLD BANNER FIRED</h4>
            <pre><span class="bad">// legacy rule — one threshold, no context</span>
if (vxnChangePct &gt; 5) {
  banner(<span class="bad">"Extreme fear surging.
         Do not short NQ."</span>);
}
<span class="bad">// fired at VXN 24.32 (+7.14%)</span>
<span class="bad">// 24.3 = ELEVATED, not extreme.</span></pre>
            <ul>
              <li><b>VXN measures expected swing, not direction.</b> It spikes on crashes <i>and</i> on violent short-squeezes.</li>
              <li><b>Rising fear below extreme = momentum confirmation.</b> Shorts on retests stay valid.</li>
              <li><b>"Don't short" belongs at capitulation</b> (VXN ≥ 30 / Δ ≥ 12%).</li>
            </ul>
          </div>
          <div class="card d4">
            <h4 style="color:var(--bull)">✓ THE FIXED TIER ENGINE</h4>
            <pre><span class="good">// level + rate + context + your rulebook</span>
tier = <span class="hl">0</span> calm · <span class="hl">1</span> building · <span class="hl">2</span> spike · <span class="hl">3</span> capitulation
<span class="hl">if</span> (yields↓ &amp;&amp; DXY↓) squeezeRisk++;
<span class="hl">if</span> (nearSessionLow) extensionFilter = on;
<span class="hl">if</span> (meanRevWeeks) prefer flush-&amp;-reclaim;</pre>
            <ul>
              <li><b>Tier 2:</b> shorts on retests only — 1 MNQ, 25-pt stops, no market orders at the lows.</li>
              <li><b>Tier 3:</b> the old "do not short" message, correctly reserved for capitulation.</li>
              <li><b>Overrides:</b> pre-10:00 lock, $500 DLL / $750 DTP, 2-bullet cap, red-folder NEWS LOCKOUT.</li>
            </ul>
          </div>
        </div>
      </section>

      <section id="tab-news" hidden>
        <div class="card d1" style="margin-bottom:14px">
          <h3><span class="dot" style="background:var(--gold);box-shadow:0 0 8px var(--gold)"></span> Data Desk · Econ Calendar + AI Decoder
            <span class="wirestat sim" id="calStat">…</span></h3>
          <div class="newslist" id="calList" style="max-height:300px"></div>
          <div class="regime" id="calAi" style="margin-top:12px"></div>
        </div>
        <div class="card d1">
          <h3><span class="dot"></span> Session Feed</h3>
          <div class="newsctl">
            <button class="chip on" data-f="all">All</button>
            <button class="chip" data-f="high">High impact</button>
            <button class="chip" data-f="DATA">Data</button>
            <button class="chip" data-f="VOL">Vol</button>
            <button class="chip" data-f="RATES">Rates / FX</button>
            <button class="chip" data-f="TECH">Tech</button>
            <input type="text" id="newsSearch" placeholder="search feed…">
          </div>
          <div class="newslist" id="newsList"></div>
        </div>
      </section>

      <section id="tab-tech" hidden>
        <div class="card d1">
          <h3><span class="dot" style="background:var(--cyan);box-shadow:0 0 8px var(--cyan)"></span> Tech News -2 · Mega-Cap Desk
            <span class="wirestat sim" id="wireStat">WIRE…</span>
            <span style="margin-left:auto;font-family:var(--mono);font-size:11px" id="techDrag"></span></h3>
          <div class="watch" id="techWatch"></div>
          <div class="sentwrap">
            <div class="sentbar" id="sentBar"></div>
            <div class="sentlbl"><span id="sentBull"></span><span id="sentNeut"></span><span id="sentBear"></span></div>
          </div>
          <div class="newsctl">
            <button class="chip on" data-tf="all">All</button>
            <button class="chip" data-tf="fresh">Last 24h</button>
            <button class="chip" data-tf="high">High impact</button>
            <button class="chip" data-tf="bull">Bullish</button>
            <button class="chip" data-tf="bear">Bearish</button>
            <button class="chip" data-tf="saved">★ Saved <span id="savedCt"></span></button>
            <select id="techSrc" title="Source filter"></select>
            <select id="techSort" title="Sort">
              <option value="new">Newest first</option>
              <option value="imp">Impact first</option>
              <option value="pts">NQ impact first</option>
            </select>
            <input type="text" id="techSearch" placeholder="search tech headlines…">
            <button class="chip" id="clearSaved">Clear saved</button>
          </div>
          <div class="tlist" id="techList"></div>
        </div>
        <div class="card d2" style="margin-top:14px">
          <h3><span class="dot" style="background:var(--gold);box-shadow:0 0 8px var(--gold)"></span> NDX Weight → NQ Point Contribution</h3>
          <div class="wtable" id="techWeights"></div>
          <div class="regime" id="techNote"></div>
        </div>
      </section>

      <section id="tab-inter" hidden>
        <div class="card d1">
          <h3><span class="dot"></span> Cross-Asset Correlation to NQ <span class="wirestat sim" id="imStat">…</span></h3>
          <div class="imgrid" id="imGrid"></div>
          <div class="regime" id="regime"></div>
        </div>
      </section>
    </main>

    <aside class="rail">
      <div class="card d1">
        <h3><span class="dot" style="background:var(--bull);box-shadow:0 0 8px var(--bull)"></span> Data Pipeline · how it is live</h3>
        <div class="pipe">
          <div class="st"><span class="n">1</span><span><b>Prices.</b> Server polls Yahoo v8 (no key): contract, ^VXN, DXY, 10Y, ES=F, GC=F, CL=F, BTC-USD + 8 mega-caps. Delayed ~10–15 min. ρ = Pearson on ~60 daily returns. Regime read computed live from these inputs.</span></div>
          <div class="st"><span class="n">2</span><span><b>Wire.</b> Google News RSS per ticker + Nasdaq/semis (48h) and CNBC Tech RSS, deduped, 180s cache. Auto-tags are estimates — verify before trading.</span></div>
          <div class="st"><span class="n">3</span><span><b>GEX.</b> FlashAlpha API (5min cache, QQQ→NQ conversion). Dealer gamma levels drawn on chart. Graceful fallback if API down or no key.</span></div>
          <div class="st"><span class="n">4</span><span><b>Pump.</b> A 0-px fragment posts into this iframe every poll; sliders and saved headlines survive.</span></div>
          <div class="st"><span class="n">5</span><span><b>Calendar + Decoder.</b> Forex Factory JSON (180s): actual vs forecast tags. AI read once per print (OPENAI_API_KEY optional). High-impact ±10 min = hard NEWS LOCKOUT.</span></div>
          <div class="st"><span class="n">6</span><span><b>Co-Pilot.</b> Browser-native TTS speaks tier flips, lockouts, guard lift, prints, bullets, DLL/DTP, GEX regime. Priority queue + cooldown. Push-to-talk ASK answers status/DLL/bullets/next release. 🔊 mutes all.</span></div>
          <div class="st err"><span class="n">!</span><span><b>Fallback.</b> Wire down → SIM CONTEXT. Prices down → SIM TAPE. GEX down → labelled offline. TTS unsupported → labelled N/A. Never an unlabelled fake.</span></div>
        </div>
        <div class="feedlines" id="feedLines"></div>
        <div class="toggle" style="margin-top:8px"><span>Use live feed when available</span><label class="sw"><input type="checkbox" id="feedT" checked><i></i></label></div>
      </div>

      <div class="card d1">
        <h3><span class="dot" style="background:var(--mag);box-shadow:0 0 8px var(--mag)"></span> Sim Context / Fallback</h3>
        <div class="scen" id="scenBtns"></div>
        <div class="toggle" style="margin-top:8px"><span>Sim tape streaming</span><label class="sw"><input type="checkbox" id="liveT" checked><i></i></label></div>
        <div class="ctl"><label>Sim tick speed <output id="spdOut">1.0×</output></label>
          <input type="range" id="spdR" min="0.5" max="4" step="0.5" value="1"></div>
        <div class="ctl"><label>Sim volatility <output id="tvolOut">1.0×</output></label>
          <input type="range" id="tvolR" min="0.3" max="3" step="0.1" value="1"></div>
        <div class="row"><button class="btn" id="sealBtn">⏭ Seal sim bar</button><button class="btn" id="resetLiveBtn">↺ Reset sim</button></div>
      </div>

      <div class="card d2">
        <h3><span class="dot"></span> Fear Engine</h3>
        <div class="ctl"><label>Rule mode</label>
          <select id="modeSel">
            <option value="fixed">Fixed · tiered engine</option>
            <option value="legacy">Legacy · blanket block (the bug)</option>
            <option value="momentum">Pure momentum · fear = short</option>
          </select></div>
        <div class="ctl"><label>Spike threshold Δ% <output id="spikeOut">5%</output></label>
          <input type="range" id="spikeR" min="2" max="12" step="0.5" value="5"></div>
        <div class="ctl"><label>Extreme VXN level <output id="extOut">30</output></label>
          <input type="range" id="extR" min="22" max="40" step="1" value="30"></div>
        <div class="toggle"><span>Mean-reversion weeks</span><label class="sw"><input type="checkbox" id="meanRevT" checked><i></i></label></div>
        <div class="toggle"><span>10:00 AM session guard</span><label class="sw"><input type="checkbox" id="guardT" checked><i></i></label></div>
      </div>

      <div class="card d3">
        <h3><span class="dot" style="background:var(--gold);box-shadow:0 0 8px var(--gold)"></span> Chart &amp; Session</h3>
        <div class="ctl"><label>Timeframe</label>
          <select id="tfSel"><option value="5m">5 minute</option><option value="15m">15 minute</option><option value="1h">1 hour</option><option value="D">Daily</option></select></div>
        <div class="ctl"><label>Session clock (EST) <output id="timeOut">—</output></label>
          <input type="range" id="timeR" min="540" max="960" step="5" value="620" style="background:linear-gradient(90deg,var(--bear),var(--amber) 15%,var(--bull) 30%,var(--cyan))"></div>
        <div class="toggle"><span>Candles / line</span><label class="sw"><input type="checkbox" id="styleT" checked><i></i></label></div>
        <div class="toggle"><span>20 MA</span><label class="sw"><input type="checkbox" id="ma20T" checked><i></i></label></div>
        <div class="toggle"><span>200 MA</span><label class="sw"><input type="checkbox" id="ma200T" checked><i></i></label></div>
        <div class="toggle"><span>VWAP</span><label class="sw"><input type="checkbox" id="vwapT" checked><i></i></label></div>
        <div class="toggle"><span>Gap zone &amp; levels</span><label class="sw"><input type="checkbox" id="guidesT" checked><i></i></label></div>
      </div>

      <div class="card d4">
        <h3><span class="dot" style="background:var(--bull);box-shadow:0 0 8px var(--bull)"></span> Risk · Your Rulebook</h3>
        <div class="ctl"><label>Structural stop (pts)</label>
          <div class="step"><button id="stopDn">−</button><input type="number" id="stopIn" value="25" min="5" max="100"><button id="stopUp">+</button></div></div>
        <div class="ctl"><label>Contracts <output id="sizeNote">1 MNQ</output></label>
          <div class="step"><button id="ctDn">−</button><input type="number" id="ctIn" value="1" min="1" max="5"><button id="ctUp">+</button></div></div>
        <div class="mlabel"><span>Trade bullets</span><span id="bulletNote">2 left</span></div>
        <div class="bullets"><button class="bullet" id="b0">● BULLET 1</button><button class="bullet" id="b1">● BULLET 2</button></div>
        <div class="ctl"><label>Session P&amp;L ($)</label>
          <div class="step"><button id="pnlDn">−25</button><input type="number" id="pnlIn" value="0" step="25"><button id="pnlUp">+25</button></div></div>
        <div class="mlabel"><span>DLL $500</span><span id="dllTxt">$0</span></div>
        <div class="meter dll"><i id="dllBar"></i></div>
        <div class="mlabel"><span>DTP $750</span><span id="dtpTxt">$0</span></div>
        <div class="meter dtp"><i id="dtpBar"></i></div>
      </div>

      <div class="card d4">
        <h3><span class="dot" style="background:var(--mag);box-shadow:0 0 8px var(--mag)"></span> Co-Pilot · Voice Desk
          <span class="wirestat sim" id="copStat">…</span></h3>
        <div class="toggle"><span>Voice callouts</span><label class="sw"><input type="checkbox" id="voiceT" checked><i></i></label></div>
        <div class="ctl"><label>Voice</label><select id="voiceSel"></select></div>
        <div class="ctl"><label>Rate <output id="vRateOut">1.0×</output></label>
          <input type="range" id="vRateR" min="0.7" max="1.4" step="0.05" value="1.02"></div>
        <div class="ctl"><label>Volume <output id="vVolOut">90%</output></label>
          <input type="range" id="vVolR" min="0" max="1" step="0.05" value="0.9"></div>
        <div class="ctl"><label>Pitch <output id="vPitchOut">1.0</output></label>
          <input type="range" id="vPitchR" min="0.6" max="1.6" step="0.1" value="1"></div>
        <div class="ctl"><label>Verbosity</label>
          <select id="vVerbSel"><option value="critical">Critical only</option><option value="standard" selected>Standard</option><option value="full">Full desk</option></select></div>
        <div class="ctl"><label>Min gap between callouts <output id="vCoolOut">12s</output></label>
          <input type="range" id="vCoolR" min="4" max="60" step="2" value="12"></div>
        <div class="toggle"><span>Read AI decoder aloud</span><label class="sw"><input type="checkbox" id="vReadT" checked><i></i></label></div>
        <div class="copwave" id="copWave"><i></i><i></i><i></i><i></i><i></i></div>
        <div class="row"><button class="btn" id="armBtn">⚡ Arm</button><button class="btn" id="testBtn">🔊 Test</button></div>
        <div class="row" style="margin-top:8px"><button class="btn" id="deskBtn">📋 Desk read</button><button class="btn" id="askBtn">🎙 Ask</button></div>
        <div class="mlabel" style="margin-top:10px"><span>Callout log</span><button class="chip" id="copClear">clear</button></div>
        <div class="clog" id="copLog"></div>
      </div>

      <div class="card d5">
        <h3><span class="dot" style="background:var(--cyan)"></span> Actions</h3>
        <div class="row"><button class="btn" id="resetBtn">↺ Reset</button><button class="btn" id="randBtn">🎲 Shuffle</button></div>
        <div class="row" style="margin-top:8px"><button class="btn" id="pngBtn">⬇ PNG</button><button class="btn" id="jsonBtn">⬇ JSON</button></div>
      </div>
    </aside>
  </div>
  <footer>PRICES: YAHOO DELAYED ~10–15M · ρ = 60D · GEX: FLASHALPHA 300s · REGIME: LIVE COMPUTED · WIRE: RSS 180s · CAL: FF JSON 180s · AI DECODER: CONTEXT ONLY · CO-PILOT: BROWSER TTS (FREE) · AUTO-TAGS ARE ESTIMATES · HAROON'S RULEBOOK: 2 TRADES / $500 DLL / $750 DTP / 10:00 EST / 1 MNQ &gt;25pt · NOT FINANCIAL ADVICE</footer>
</div>
<div class="toasts" id="toasts"></div>

<script>
'use strict';
(function(){
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const fmt=(n,d)=>n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});
const LS='nqcmd-v36';
const esc=s=>String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));

const DEF={scenario:'today',tf:'5m',mode:'fixed',spike:5,extreme:30,simMin:620,guard:true,meanRev:true,
  candles:true,ma20:true,ma200:true,vwap:true,guides:true,stop:25,ct:1,pnl:0,bullets:[false,false],sound:true,
  live:true,speed:1,tvol:1,useFeed:true,
  voice:true,vRate:1.02,vVol:0.9,vPitch:1,vVerb:'standard',vCool:12,vReadAI:true,vName:''};
let S=Object.assign({},DEF,{bullets:[false,false]});
let saved={};
try{const h=JSON.parse(localStorage.getItem(LS)||'null');if(h&&h.S)S=Object.assign(S,h.S);if(h&&h.saved)saved=h.saved;}catch(e){}
function persist(){try{localStorage.setItem(LS,JSON.stringify({S:S,saved:saved}))}catch(e){}}

let seedSalt=0,lastTier=null,audio=null,undoSnap=null;
let techF='all',techQ='',techTk=null,techSort='new',techSrc='all',lastTechSc=null;
let liveStore={},lastLivePrice=null,tickFlash=0;
let FEED={ok:false,ts:0,poll:30,contract:'NQ=F',c5:[],cD:[],price:null,macro:{},watch:{},im:{},corr:{},errs:[],levels:null,news:[],newsTs:0,newsErrs:[],cal:null,calai:null,gex:null,gexErr:null};

const NDXW={NVDA:8.4,AAPL:8.8,MSFT:7.9,AMZN:5.2,GOOGL:5.0,META:4.6,TSLA:3.1,AVGO:3.4};

const SC={
 today:{label:'DEC 22 · DATA MISS',vxn:24.32,vxnD:7.14,dxy:106.01,dxyD:-.15,y10:5.01,y10D:-.01,
  nq:27862,gap:[27800,28180],low:27710,supply:28040,vol5:26,
  k5:[[0,28050],[.15,28180],[.3,28160],[.42,27980],[.5,27800],[.58,27710],[.66,27873],[.74,27840],[.82,27745],[.9,27790],[1,27862]],
  kD:[[0,26200],[.5,27400],[.8,28300],[.93,28180],[1,27862]],volD:170,
  regime:'<b>GROWTH SCARE, WATCH THE SQUEEZE.</b> Confidence miss + VXN spike confirms downside momentum; flat-to-down yields + soft dollar keep the squeeze alive. Short retests, never the hole.',
  corr:{ES:.94,VXN:-.86,DXY:-.31,'10Y':-.12,GC:.18,CL:-.22,BTC:.41},
  im:{ES:6912.5,ESd:-.62,GC:2748.2,GCd:.31,CL:71.84,CLd:-.88,BTC:97420,BTCd:-1.4},
  watch:{NVDA:[146.2,-2.3],AAPL:[244.8,.4],MSFT:[452.1,.2],AMZN:[228.4,-.9],GOOGL:[196.3,-.5],META:[612.7,-1.2],TSLA:[412.5,-3.1],AVGO:[232.6,-1.6]},
  tech:[
   {t:'09:12',src:'REUTERS TECH',imp:'high',sent:'bear',tk:['NVDA','AVGO'],pts:-32,hl:'NVDA slips premarket as export-curbs chatter resurfaces around AI accelerators.',sum:'Semis lead the gap-down; AVGO sympathizes. Watch for a retest, not a chase.'},
   {t:'08:47',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['TSLA'],pts:-26,hl:'TSLA lower after delivery-cut worries hit the tape ahead of the confidence miss.',sum:'High-beta name amplifying risk-off; drag beyond its index weight.'},
   {t:'08:15',src:'CNBC TECH',imp:'med',sent:'bull',tk:['AAPL'],pts:10,hl:'AAPL holds green on services-strength checks; defenders at the shelf.',sum:'The cushion in the mega-cap tape.'},
   {t:'07:58',src:'THE VERGE',imp:'med',sent:'neut',tk:['MSFT'],pts:4,hl:'MSFT cloud guidance intact; Azure checks steady into the print.',sum:'Neutral-to-firm; keeps a bid under rebounds.'},
   {t:'07:31',src:'WIRED',imp:'med',sent:'bear',tk:['META'],pts:-14,hl:'META ad-channel checks soft; agencies report Q1 pacing below plan.',sum:'Consumer-confidence miss and ad softness rhyme.'},
   {t:'06:50',src:'REUTERS TECH',imp:'low',sent:'neut',tk:['GOOGL'],pts:-6,hl:'GOOGL antitrust headline risk simmering; no new ruling today.',sum:'Background noise, not a trigger.'},
   {t:'06:12',src:'BLOOMBERG TECH',imp:'med',sent:'bear',tk:['AMZN'],pts:-12,hl:'AMZN logistics-cost note circulates; margins questioned.',sum:'Adds to the consumer-weakness narrative.'},
   {t:'05:40',src:'CNBC TECH',imp:'low',sent:'bull',tk:['AVGO'],pts:5,hl:'AVGO AI custom-silicon orders intact per supply-chain checks.',sum:'First name to reclaim on a squeeze.'}],
  news:[
   {t:'10:00',tag:'DATA',imp:'high',txt:'CB Consumer Confidence 92.2 vs 103.3 est — 11-pt miss.',sub:'growth scare headline'},
   {t:'10:00',tag:'VOL',imp:'high',txt:'VXN +7.14% to 24.32 — elevated fear, NOT capitulation (30+).',sub:'tier-2: short retests only, 1 MNQ'},
   {t:'10:00',tag:'DATA',imp:'low',txt:'Richmond Manufacturing 4 vs 3 est — non-event.',sub:'ignore'},
   {t:'09:30',tag:'VOL',imp:'med',txt:'NQ opens inside gap, flushes then reclaims the open.',sub:'gap-and-go vs fill undecided'},
   {t:'08:30',tag:'RATES',imp:'med',txt:'10Y steady, DXY soft — no dollar bid into the miss.',sub:'squeeze risk on the table'},
   {t:'04:00',tag:'VOL',imp:'high',txt:'Overnight gap down on confidence jitters.',sub:'gap zone = overhead resistance'}]},
 calm:{label:'CALM DRIFT',vxn:15.2,vxnD:.8,dxy:105.4,dxyD:.1,y10:4.98,y10D:.02,
  nq:28410,gap:[28300,28420],low:28280,supply:28520,vol5:14,
  k5:[[0,28300],[.3,28330],[.55,28280],[.75,28370],[1,28410]],kD:[[0,26800],[.6,27800],[1,28410]],volD:120,
  regime:'<b>RISK-ON GRIND.</b> Quiet tape; pullbacks to the 20 MA are the A+ entries. No fear override.',
  corr:{ES:.96,VXN:-.78,DXY:-.22,'10Y':.1,GC:.05,CL:.15,BTC:.5},
  im:{ES:7048,ESd:.3,GC:2731,GCd:-.1,CL:72.6,CLd:.4,BTC:99800,BTCd:1.1},
  watch:{NVDA:[149.8,.6],AAPL:[246.2,.5],MSFT:[455.0,.4],AMZN:[230.9,.3],GOOGL:[198.1,.4],META:[620.4,.6],TSLA:[428.0,.8],AVGO:[236.9,.5]},
  tech:[
   {t:'09:40',src:'CNBC TECH',imp:'med',sent:'bull',tk:['NVDA','AVGO'],pts:14,hl:'AI capex checks steady; semis grind higher on quiet volume.',sum:'Pullbacks to the 20 MA are the entries.'},
   {t:'08:20',src:'THE VERGE',imp:'low',sent:'bull',tk:['AAPL'],pts:8,hl:'AAPL services momentum continues.',sum:'Slow lift under the index.'},
   {t:'07:05',src:'WIRED',imp:'low',sent:'neut',tk:['MSFT','GOOGL'],pts:3,hl:'Cloud pricing stable; enterprise budgets unchanged.',sum:'Nothing to fade.'}],
  news:[{t:'10:05',tag:'VOL',imp:'low',txt:'VXN quiet — trend structure intact.',sub:'tier-0'}]},
 building:{label:'FEAR BUILDING',vxn:21.6,vxnD:4.2,dxy:105.9,dxyD:.3,y10:5.04,y10D:.03,
  nq:28050,gap:[28020,28200],low:27980,supply:28200,vol5:20,
  k5:[[0,28200],[.3,28160],[.6,28080],[.8,27980],[1,28050]],kD:[[0,27200],[.7,28300],[1,28050]],volD:150,
  regime:'<b>DISTRIBUTION.</b> Fear building with a fading tape + firm dollar + rising yields. Shorts on pullbacks aligned.',
  corr:{ES:.95,VXN:-.88,DXY:-.45,'10Y':-.3,GC:.25,CL:-.3,BTC:.35},
  im:{ES:6960,ESd:-.4,GC:2755,GCd:.4,CL:71.2,CLd:-.6,BTC:96200,BTCd:-.9},
  watch:{NVDA:[147.5,-.9],AAPL:[243.6,-.3],MSFT:[450.2,-.5],AMZN:[227.1,-.7],GOOGL:[195.8,-.6],META:[608.9,-.9],TSLA:[418.2,-1.4],AVGO:[233.8,-.8]},
  tech:[
   {t:'09:55',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['NVDA'],pts:-16,hl:'Semi orders show digestion; channel checks trim Q1 builds.',sum:'Short pullbacks, do not chase breaks.'},
   {t:'08:35',src:'REUTERS TECH',imp:'med',sent:'bear',tk:['TSLA'],pts:-12,hl:'TSLA price-target trims stack up.',sum:'Beta drag in a fading tape.'},
   {t:'07:15',src:'CNBC TECH',imp:'med',sent:'neut',tk:['MSFT'],pts:-4,hl:'MSFT slips with the tape despite intact fundamentals.',sum:'Sympathy selling.'}],
  news:[{t:'10:10',tag:'VOL',imp:'med',txt:'VXN building, trend down.',sub:'tier-1'}]},
 capit:{label:'CAPITULATION',vxn:33.8,vxnD:14.6,dxy:106.6,dxyD:.6,y10:4.88,y10D:-.13,
  nq:27310,gap:[27600,28100],low:27180,supply:27600,vol5:46,
  k5:[[0,28100],[.25,27900],[.5,27600],[.7,27350],[.85,27180],[1,27310]],kD:[[0,27600],[.7,28200],[1,27310]],volD:260,
  regime:'<b>CAPITULATION.</b> Extreme fear: late shorts get squeezed HERE. No new shorts at the lows; mean-reversion longs only after a flush &amp; reclaim close.',
  corr:{ES:.97,VXN:-.93,DXY:-.1,'10Y':-.55,GC:.6,CL:-.5,BTC:.2},
  im:{ES:6740,ESd:-2.1,GC:2790,GCd:1.2,CL:69.4,CLd:-2.4,BTC:91800,BTCd:-4.2},
  watch:{NVDA:[138.4,-5.2],AAPL:[236.9,-2.4],MSFT:[436.8,-2.6],AMZN:[219.6,-3.1],GOOGL:[189.4,-2.8],META:[586.2,-3.6],TSLA:[391.7,-5.4],AVGO:[222.1,-4.1]},
  tech:[
   {t:'09:58',src:'REUTERS TECH',imp:'high',sent:'bear',tk:['NVDA','AVGO'],pts:-70,hl:'Semis in free-fall as forced de-risking hits AI names.',sum:'Capitulation tier: NO new shorts here.'},
   {t:'09:31',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['TSLA','META'],pts:-48,hl:'High-beta megas flush on margin-call chatter.',sum:'Wait for the reclaim close.'},
   {t:'08:02',src:'WIRED',imp:'med',sent:'neut',tk:['AAPL','MSFT'],pts:-20,hl:'Even the defenders break as cash is raised everywhere.',sum:'Correlations go to 1; sizing matters most.'}],
  news:[{t:'10:02',tag:'VOL',imp:'high',txt:'VXN extreme — capitulation tier active.',sub:'no new shorts at lows'}]},
 crush:{label:'VOL CRUSH',vxn:19.4,vxnD:-8.9,dxy:105.2,dxyD:-.4,y10:5.06,y10D:.05,
  nq:28520,gap:[28300,28400],low:28290,supply:28600,vol5:16,
  k5:[[0,28300],[.3,28290],[.6,28400],[.85,28480],[1,28520]],kD:[[0,27000],[.7,28100],[1,28520]],volD:130,
  regime:'<b>SQUEEZE / VOL CRUSH.</b> Fear unwinding, shorts covering. Longs with trend; do NOT fade strength.',
  corr:{ES:.96,VXN:-.85,DXY:-.35,'10Y':.2,GC:-.1,CL:.2,BTC:.6},
  im:{ES:7080,ESd:.9,GC:2722,GCd:-.4,CL:73.1,CLd:.9,BTC:101200,BTCd:2.3},
  watch:{NVDA:[152.6,2.4],AAPL:[247.9,.9],MSFT:[458.3,1.1],AMZN:[233.2,1.3],GOOGL:[200.2,1.0],META:[628.1,1.6],TSLA:[436.4,2.9],AVGO:[240.8,2.1]},
  tech:[
   {t:'09:44',src:'CNBC TECH',imp:'high',sent:'bull',tk:['NVDA','AVGO'],pts:38,hl:'Semi squeeze as shorts cover into the vol crush.',sum:'Longs with trend; do not fade strength.'},
   {t:'08:50',src:'BLOOMBERG TECH',imp:'med',sent:'bull',tk:['TSLA'],pts:22,hl:'High-beta leads the squeeze as fear unwinds.',sum:'Yesterday\'s drag now lifts hardest.'},
   {t:'07:20',src:'THE VERGE',imp:'low',sent:'bull',tk:['META','AMZN'],pts:14,hl:'Ad and commerce checks revise up; consumer fears look overdone.',sum:'Respect the tape, not yesterday\'s headline.'}],
  news:[{t:'10:08',tag:'VOL',imp:'med',txt:'Vol crush — gap fully filled.',sub:'shorts covering'}]}
};

/* ---------- feed intake ---------- */
function etDate(t){return new Date(t*1000).toLocaleDateString('en-CA',{timeZone:'America/New_York'})}
function computeLevels(){const c5=FEED.c5,cD=FEED.cD;if(!c5.length)return null;
 const lastDay=etDate(c5[c5.length-1].t);
 const sess=c5.filter(x=>etDate(x.t)===lastDay);
 if(!sess.length)return null;
 const open=sess[0].o,low=Math.min(...sess.map(x=>x.l)),high=Math.max(...sess.map(x=>x.h));
 const prev=cD.length>=2?cD[cD.length-2].c:(FEED.prev||open);
 return{gap:[Math.min(open,prev),Math.max(open,prev)],open:open,low:low,supply:high,prev:prev}}
function onFeed(p){if(!p)return;
 FEED.ts=p.ts||Date.now()/1000;FEED.poll=p.poll||30;FEED.contract=p.contract||'NQ=F';
 FEED.errs=p.errs||[];
 FEED.c5=(p.c5&&p.c5.ok)?p.c5.candles:[];
 FEED.cD=(p.cD&&p.cD.ok)?p.cD.candles:[];
 FEED.price=(p.c5&&p.c5.ok&&p.c5.price)?p.c5.price:(FEED.c5.length?FEED.c5[FEED.c5.length-1].c:null);
 FEED.prev=p.c5?p.c5.prev:null;
 FEED.macro={};
 if(p.vxn&&p.vxn.ok)FEED.macro.vxn=p.vxn.last,FEED.macro.vxnD=p.vxn.chg;
 if(p.dxy&&p.dxy.ok)FEED.macro.dxy=p.dxy.last,FEED.macro.dxyD=p.dxy.chg;
 if(p.y10&&p.y10.ok)FEED.macro.y10=p.y10.last,FEED.macro.y10D=(p.y10.chg||0)/100;
 FEED.watch={};
 Object.keys(NDXW).forEach(w=>{const q=p['w_'+w];if(q&&q.ok)FEED.watch[w]=[q.last,q.chg]});
 FEED.im={};FEED.corr=p.imcorr||{};
 [['es','ES'],['gc','GC'],['cl','CL'],['btc','BTC']].forEach(pr=>{const q=p[pr[0]];
  if(q&&q.ok&&q.last!=null){FEED.im[pr[1]]=q.last;FEED.im[pr[1]+'d']=q.chg||0}});
 if(p.news){FEED.news=p.news.ok?p.news.items:[];FEED.newsTs=p.news.ts||0;FEED.newsErrs=p.news.errs||[];}
 FEED.cal=(p.cal&&p.cal.ok)?p.cal:null;FEED.calai=p.calai||null;
 FEED.gex=(p.gex&&p.gex.ok)?p.gex:null;FEED.gexErr=(p.gex&&p.gex.err)?p.gex.err:null;
 FEED.ok=!!(S.useFeed&&FEED.c5.length>10&&FEED.price);
 FEED.levels=computeLevels();
 lastLivePrice=null;cache={};
 update(false);
}
function effLive(){return S.useFeed&&FEED.ok&&(Date.now()/1000-FEED.ts)<FEED.poll*4}
function wireLive(){return S.useFeed&&FEED.news.length>0&&(Date.now()/1000-FEED.newsTs)<900}
function activeSC(){const b=SC[S.scenario];if(!effLive())return b;
 const L=FEED.levels||{gap:b.gap,low:b.low,supply:b.supply};
 const w=Object.keys(b.watch).map(k=>[k,FEED.watch[k]||b.watch[k]]);
 return Object.assign({},b,{nq:FEED.price,vxn:FEED.macro.vxn!=null?FEED.macro.vxn:b.vxn,
  vxnD:FEED.macro.vxnD!=null?FEED.macro.vxnD:b.vxnD,dxy:FEED.macro.dxy!=null?FEED.macro.dxy:b.dxy,
  dxyD:FEED.macro.dxyD!=null?FEED.macro.dxyD:b.dxyD,y10:FEED.macro.y10!=null?FEED.macro.y10:b.y10,
  y10D:FEED.macro.y10D!=null?FEED.macro.y10D:b.y10D,gap:L.gap,low:L.low,supply:L.supply,
  watch:Object.fromEntries(w),im:Object.assign({},b.im,FEED.im||{}),corr:Object.assign({},b.corr,FEED.corr||{})})}
function ageStr(ts){const s=Math.max(0,Date.now()/1000-ts);
 if(s<60)return Math.floor(s)+'s';if(s<3600)return Math.floor(s/60)+'m';
 if(s<86400)return Math.floor(s/3600)+'h';return Math.floor(s/86400)+'d'}
function renderFeedLines(){const el=$('#feedLines');const live=effLive();
 const age=Math.max(0,Math.round(Date.now()/1000-FEED.ts));
 let h='<span class="'+(live?'ok':'bad')+'">'+(live?'● PRICES LIVE · '+FEED.contract+' · '+FEED.c5.length+'×5m · '+age+'s ago':'● SIM TAPE · prices unavailable/disabled')+'</span>';
 h+='<span class="'+(wireLive()?'ok':'bad')+'">'+(wireLive()?'● WIRE LIVE · '+FEED.news.length+' headlines · '+ageStr(FEED.newsTs)+' ago':'● WIRE DOWN · sim context shown')+'</span>';
 h+='<span class="'+(FEED.cal?'ok':'bad')+'">'+(FEED.cal?'● CAL LIVE · '+FEED.cal.events.length+' USD events · '+ageStr(FEED.cal.ts)+' ago':'● CAL DOWN · FF feed unavailable')+'</span>';
 h+='<span class="'+(FEED.gex?'ok':'bad')+'">'+(FEED.gex?'● GEX LIVE · '+ageStr(FEED.gex.ts)+' ago':FEED.gexErr?'● GEX DOWN · '+esc(FEED.gexErr):'● GEX OFFLINE · add FLASHALPHA_KEY')+'</span>';
 h+='<span class="'+(FEED.macro.vxn!=null?'ok':'bad')+'">^VXN '+(FEED.macro.vxn!=null?fmt(FEED.macro.vxn,2):'—')+'</span>';
 h+='<span class="'+(FEED.macro.dxy!=null?'ok':'bad')+'">DXY '+(FEED.macro.dxy!=null?fmt(FEED.macro.dxy,2):'—')+'</span>';
 h+='<span class="'+(FEED.macro.y10!=null?'ok':'bad')+'">10Y '+(FEED.macro.y10!=null?fmt(FEED.macro.y10,2)+'%':'—')+'</span>';
 h+='<span class="'+(FEED.im.GC!=null?'ok':'bad')+'">GC '+(FEED.im.GC!=null?fmt(FEED.im.GC,1):'—')+'</span>';
 h+='<span class="'+(FEED.im.BTC!=null?'ok':'bad')+'">BTC '+(FEED.im.BTC!=null?fmt(FEED.im.BTC,0):'—')+'</span>';
 h+='<span class="'+(Object.keys(FEED.watch).length===8?'ok':'bad')+'">watch '+Object.keys(FEED.watch).length+'/8</span>';
 if(FEED.errs.length)h+='<span class="bad">price errs: '+esc(FEED.errs.join(', '))+'</span>';
 if(FEED.newsErrs.length)h+='<span class="bad">wire errs: '+esc(FEED.newsErrs.join(' | '))+'</span>';
 el.innerHTML=h;
 $('#symLabel').textContent=effLive()?FEED.contract:'SIM · '+SC[S.scenario].label;
 const lp=$('#livePill');
 if(live){lp.className='pill live';lp.innerHTML='<i style="display:inline-block;width:6px;height:6px;border-radius:50%;background:currentColor;margin-right:6px;animation:blink 1s infinite"></i>LIVE · DELAYED ~10–15M';}
 else{lp.className='pill warn';lp.textContent='SIM TAPE';}
 const b=$('#liveBadge');b.className='livebadge'+(live?'':' paused');
 b.innerHTML='<i></i>'+(live?'LIVE·DELAYED':'SIM');
 $('#autoPill').textContent='poll '+FEED.poll+'s';
}

/* ---------- sim engine ---------- */
function mulberry(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function pathAt(k,t){for(let i=0;i<k.length-1;i++){const a=k[i],b=k[i+1];if(t>=a[0]&&t<=b[0]){const u=(t-a[0])/(b[0]-a[0]||1),s=u*u*(3-2*u);return a[1]+(b[1]-a[1])*s}}return k[k.length-1][1]}
function genCandles(k,n,vol,seed){const r=mulberry(seed);const out=[];let prev=pathAt(k,0);
 for(let i=0;i<n;i++){const t=i/(n-1),base=pathAt(k,t),close=base+(r()-.5)*vol,open=prev;
  const h=Math.max(open,close)+r()*vol*.6,l=Math.min(open,close)-r()*vol*.6;
  out.push({o:open,h,l,c:close,v:Math.round(300+r()*900*(1+Math.abs(close-open)/vol))});prev=close}
 return out}
function agg(c,f){const out=[];for(let i=0;i<c.length;i+=f){const g=c.slice(i,i+f);if(!g.length)break;
 out.push({o:g[0].o,h:Math.max(...g.map(x=>x.h)),l:Math.min(...g.map(x=>x.l)),c:g[g.length-1].c,v:g.reduce((s,x)=>s+x.v,0),t:g[0].t})}return out}
function ma(c,p){const out=new Array(c.length).fill(null);let s=0;for(let i=0;i<c.length;i++){s+=c[i].c;if(i>=p)s-=c[i-p].c;if(i>=p-1)out[i]=s/p}return out}
function vwapArr(c){const out=[];let pv=0,vv=0;for(let i=0;i<c.length;i++){const tp=(c[i].h+c[i].l+c[i].c)/3;pv+=tp*(c[i].v||1);vv+=(c[i].v||1);out.push(vv?pv/vv:null)}return out}
function genLine(end,dPct,n,seed){const r=mulberry(seed);const start=end/(1+dPct/100);const out=[];let p=start;
 for(let i=0;i<n;i++){const t=i/(n-1);p=start+(end-start)*t+(r()-.5)*Math.abs(end-start||end*.01)*.35;out.push(p)}out[n-1]=end;return out}
function liveKey(){return S.scenario+'|'+S.tf+'|'+seedSalt}
function barSec(){return S.tf==='5m'?12:S.tf==='15m'?20:S.tf==='1h'?30:45}
function getLive(){const k=liveKey();if(!liveStore[k]){const sc=SC[S.scenario];
  liveStore[k]={c:[],f:{o:sc.nq,h:sc.nq,l:sc.nq,c:sc.nq,v:140},el:0,seals:0}}return liveStore[k]}
function sealBar(L){L.c.push({o:L.f.o,h:L.f.h,l:L.f.l,c:L.f.c,v:Math.round(L.f.v)});if(L.c.length>600)L.c.shift();
 L.f={o:L.f.c,h:L.f.c,l:L.f.c,c:L.f.c,v:90};L.el=0;L.seals++}
function doTick(dt){const L=getLive(),sc=SC[S.scenario];const vol=sc.vol5*S.tvol;
 const drift=(Math.random()-.5)*vol*.22*dt+(sc.nq-L.f.c)*.004*dt;
 L.f.c=clamp(L.f.c+drift,sc.nq-vol*7,sc.nq+vol*7);
 L.f.h=Math.max(L.f.h,L.f.c);L.f.l=Math.min(L.f.l,L.f.c);L.f.v+=Math.random()*55*dt;
 L.el+=dt;if(L.el>=barSec())sealBar(L)}

let cache={};
function series(){const live=effLive();const key=(live?'L':'S')+'|'+S.scenario+'|'+S.tf+'|'+seedSalt+'|'+(live?FEED.ts:0);
 if(cache[key])return cache[key];
 let full,tfMin;
 if(live){tfMin=S.tf==='D'?1440:S.tf==='5m'?5:S.tf==='15m'?15:60;
  full=S.tf==='D'?FEED.cD.slice():agg(FEED.c5,S.tf==='5m'?1:S.tf==='15m'?3:12)}
 else{const sc=SC[S.scenario];
  if(S.tf==='D'){full=genCandles(sc.kD,260,sc.volD,7+seedSalt);tfMin=1440}
  else{const b=genCandles(sc.k5,320,sc.vol5,13+seedSalt);const f=S.tf==='5m'?1:S.tf==='15m'?3:12;full=agg(b,f);tfMin=5*f}
  full[full.length-1].c=sc.nq;const L=liveStore[liveKey()];if(L&&(L.c.length||L.f))full=full.concat(L.c,[L.f])}
 const m20=ma(full,20),m200=ma(full,200),vw=vwapArr(full);
 const N=S.tf==='D'?130:150;const st=Math.max(0,full.length-N);
 const out={c:full.slice(st),m20:m20.slice(st),m200:m200.slice(st),vw:vw.slice(st),tfMin};
 cache[key]=out;return out}

/* ---------- v3.3 calendar helpers ---------- */
function calEvents(){return (FEED.cal&&FEED.cal.events)||[]}
function newsLock(){const c=FEED.cal;if(!c)return null;
 return calEvents().find(e=>e.impact==='High'&&e.date===c.today&&Math.abs(S.simMin-e.min)<=10)||null}
function newsWarn(){const c=FEED.cal;if(!c)return null;
 return calEvents().find(e=>e.impact!=='High'&&e.date===c.today&&Math.abs(S.simMin-e.min)<=5)||null}
function nextRelease(){const c=FEED.cal;if(!c)return null;
 return calEvents().filter(e=>e.date===c.today&&e.impact!=='Low'&&e.min>S.simMin)
  .sort((a,b)=>a.min-b.min)[0]||null}

function engine(){const sc=activeSC(),v=sc.vxn,d=sc.vxnD;
 const squeeze=sc.y10D<0&&sc.dxyD<0;
 const nearLow=sc.nq<sc.low+(sc.gap[0]-sc.low)*.3;
 let tier=0;
 if(v>=S.extreme||d>=S.spike*2.4)tier=3;
 else if(d>=S.spike||v>=S.extreme-4)tier=2;
 else if(d>=S.spike*.6||v>=18)tier=1;
 return{tier,squeeze,nearLow,v,d,sc}}
const TIER_COLS=['#3ddc84','#ffb020','#ff8a3d','#e455f7'];
const TIER_NAMES=['T0 CALM','T1 BUILDING','T2 SPIKE','T3 CAPITULATION'];

function verdict(){const e=engine(),sc=e.sc;const T=[];
 const locked=S.pnl<=-500||S.pnl>=750;
 const pre=S.guard&&S.simMin<600;
 const spent=S.bullets[0]&&S.bullets[1];
 let color,title,icon,body,shortP,longP,play=[];
 if(locked){color='var(--bear)';icon='🛑';title=S.pnl<=-500?'SESSION LOCKED — $500 DLL HIT':'SESSION LOCKED — $750 DTP HIT';
  body='Hard stop reached. Platform rules override every signal. Close the charts, journal, come back tomorrow.';
  shortP='NO TRADES';longP='NO TRADES';T.push(['block','DLL/DTP override active']);}
 else if(pre){color='var(--amber)';icon='⏳';title='PRE-10:00 LOCK — OBSERVE ONLY';
  body='No trades before 10:00 AM EST. The 9:30 fakeout and 10:00 data live inside this window. Mark levels, touch nothing.';
  shortP='LOCKED';longP='LOCKED';T.push(['warn','clock '+fmtTime(S.simMin)+' < 10:00']);}
 else if(newsLock()){const ne=newsLock();
  color='var(--bear)';icon='🔒';title='NEWS LOCKOUT — '+ne.title.toUpperCase()+' '+fmtTime(ne.min)+' ET';
  body='Red-folder release inside ±10 min. Spreads widen, stops slip, fills lie. Hard rule like your DLL — no entries until '+fmtTime(ne.min+10)+'. Watch the reaction, trade the structure after.';
  shortP='STAND ASIDE';longP='STAND ASIDE';T.push(['block','high-impact window ±10m']);}
 else if(S.mode==='legacy'){
  if(e.d>5){color='var(--bear)';icon='🚨';title='VXN SPIKING (+'+fmt(e.d,2)+'%) — Extreme fear surging. Do not short NQ.';
   body='LEGACY BLANKET RULE (the bug): one Δ% threshold, no level check, no context. Switch to Fixed mode.';
   shortP='BLOCKED (blanket)';longP='unrestricted';T.push(['block','legacy blanket block']);}
  else{color='var(--bull)';icon='✅';title='No fear alert (legacy)';body='Δ below the 5% blanket threshold.';shortP='allowed';longP='allowed';}}
 else if(S.mode==='momentum'){
  color=e.d>3?'var(--bear)':'var(--bull)';icon=e.d>3?'🐻':'';
  title=e.d>3?'BEARISH MOMENTUM — SHORT BIAS':'CALM / BULLISH BIAS';
  body='Pure-momentum mode: no exhaustion guard. Fixed mode is safer for your rulebook.';
  shortP=e.d>3?'aggressive':'neutral';longP=e.d>3?'counter-trend':'with trend';
  T.push(['warn','no capitulation guard']);}
 else{
  const names=['CALM — TREND PLAYBOOK LIVE','FEAR BUILDING — SHORTS ALIGNED','VOL SPIKE — SHORT RETESTS ONLY','CAPITULATION — NO NEW SHORTS AT LOWS'];
  const icons=['🟢','','','🟣'];
  color=TIER_COLS[e.tier];icon=icons[e.tier];title=names[e.tier];
  if(e.tier===0){body='VXN '+fmt(e.v,1)+' (Δ'+fmt(e.d,1)+'%) = quiet tape. Pullbacks with the 200 MA; daily S/R first.';
   shortP='with trend';longP='with trend';play=['Pullback to 20 MA + rejection → enter.','Stop = structure; >25 pts → 1 MNQ.'];
   T.push(['ok','calm tape']);}
  if(e.tier===1){body='Fear rising WITH the downtrend confirms momentum. Short pullbacks into the 20/200 MA; no chasing.';
   shortP='pullbacks only';longP='daily S/R only';play=['Short retest of '+fmt(sc.gap[0],0)+' / 20 MA with rejection.','No market orders into extension.'];
   T.push(['ok','fear rising with trend']);}
  if(e.tier===2){body='Δ+'+fmt(e.d,2)+'% with VXN '+fmt(e.v,1)+' (< '+S.extreme+') = ELEVATED, not capitulation. Shorts valid on retests of '+fmt(sc.gap[0],0)+' only. 1 MNQ, 25-pt stops, no shorting the lows.';
   shortP='RETESTS ONLY · 1 MNQ';longP=S.meanRev?'flush-&-reclaim at '+fmt(sc.low,0):'counter-trend, tight';
   play=['Short: rejection at '+fmt(sc.gap[0],0)+'–'+fmt(sc.supply,0)+' after 10:05.','Long (mean-rev): 5-min close back above '+fmt(sc.low,0)+' after a flush.','Never enter during the spike candle.'];
   T.push(['ok','Δ ≥ spike threshold → tier 2']);T.push(['ok','VXN < extreme → NOT capitulation']);}
  if(e.tier===3){body='VXN '+fmt(e.v,1)+' / Δ'+fmt(e.d,1)+'% = EXTREME fear. Late shorts get squeezed HERE. No new shorts at the lows; longs only after a flush & reclaim close.';
   shortP='NO NEW SHORTS AT LOWS';longP='after reclaim close';
   play=['Wait: flush below '+fmt(sc.low,0)+' then 5-min reclaim close.','Long stop below flush low; >25 pts → skip or tighten.','Shorts resume on retest of '+fmt(sc.supply,0)+'.'];
   T.push(['block','capitulation conditions met']);}
  if(e.squeeze)T.push(['warn','yields↓ + DXY↓ → squeeze risk']);
  if(e.nearLow)T.push(['warn','near session low → extension filter ON']);
  if(S.meanRev)T.push(['info','mean-reversion weeks: prefer reclaim longs']);
  if(FEED.gex){const ng=String(FEED.gex.regime||'').toLowerCase().indexOf('neg')>=0;
   T.push([ng?'warn':'ok',ng?'GEX negative → amplified vol, no fades':'GEX positive → mean-rev friendly']);}
  const nw=newsWarn();if(nw)T.push(['warn',nw.title+' '+fmtTime(nw.min)+' — let the candle close']);
  const nx=nextRelease();if(nx)T.push(['info','next: '+nx.title+' '+fmtTime(nx.min)]);
  if(spent)T.push(['block','2 bullets spent → observe only']);
  T.push([effLive()?'ok':'warn',effLive()?'prices: LIVE delayed':'prices: SIM fallback']);
  T.push([wireLive()?'ok':'warn',wireLive()?'wire: LIVE headlines':'wire: SIM context']);
 }
 if(S.stop>25)T.push(['info','stop > 25 pts → size locked 1 MNQ']);
 return{color,title,body,shortP,longP,play,T,icon,e};
}
function renderVerdict(){const v=verdict();const el=$('#verdict');
 el.style.color=v.color;el.style.borderColor=v.color;
 el.style.background='linear-gradient(180deg,var(--panel),var(--panel2))';
 el.style.boxShadow='0 0 34px -8px '+v.color;
 let h='<div class="vhead"><span class="vicon">'+v.icon+'</span><h2>'+v.title+'</h2><span class="vtag">'+S.mode.toUpperCase()+'</span></div><p>'+v.body+'</p>';
 if(S.mode==='fixed'){h+='<div class="ladder">'+TIER_NAMES.map((n,i)=>{const on=i===v.e.tier;
   return '<span class="lad'+(on?' on':'')+'" style="'+(on?'background:'+TIER_COLS[i]+';border-color:'+TIER_COLS[i]+';color:#05070d':'')+'">'+n+'</span>'}).join('')+'</div>';}
 h+='<div class="policies"><span class="pol"><b style="color:var(--bear)">SHORT:</b> '+v.shortP+'</span><span class="pol"><b style="color:var(--bull)">LONG:</b> '+v.longP+'</span><span class="pol"><b style="color:var(--cyan)">SIZE:</b> '+(S.stop>25?1:S.ct)+' MNQ · '+S.stop+'pt</span></div>';
 if(v.play.length)h+='<ul class="playbook">'+v.play.map(p=>'<li>'+p+'</li>').join('')+'</ul>';
 if(v.T.length)h+='<div class="trace">'+v.T.map(t=>'<span class="tr '+t[0]+'">'+esc(t[1])+'</span>').join('')+'</div>';
 el.innerHTML=h;
 const t=v.e.tier+(S.mode==='legacy'?9:0);
 if(lastTier!==null&&t!==lastTier){ping(660);setTimeout(function(){ping(880)},120);}
 lastTier=t;
 copilotScan();
}

const dpr=()=>Math.min(2,window.devicePixelRatio||1);
function sizeCanvas(cv,fixedH){const w=cv.parentElement.clientWidth,h=fixedH||cv.parentElement.clientHeight||44;
 cv.width=Math.max(1,Math.round(w*dpr()));cv.height=Math.max(1,Math.round(h*dpr()));
 cv.style.width=w+'px';cv.style.height=h+'px';
 const ctx=cv.getContext('2d');ctx.setTransform(dpr(),0,0,dpr(),0,0);return{ctx,w,h}}
let mouse=null;
function drawMain(){const cv=$('#nqChart');const{ctx,w,h}=sizeCanvas(cv);const sc=activeSC();const sr=series();
 const c=sr.c,N=c.length;if(!N)return;
 const padR=64,padB=20,padT=8,volH=h*.15,plotW=w-padR-8,plotH=h-padB-volH-padT;
 let mn=Math.min(...c.map(x=>x.l)),mx=Math.max(...c.map(x=>x.h));
 if(S.guides&&S.tf!=='D'){mx=Math.max(mx,sc.gap[1]*1.001);mn=Math.min(mn,sc.low*.999)}
 const pad=(mx-mn)*.04||1;mn-=pad;mx+=pad;
 const X=i=>8+plotW*(i+.5)/N,Y=p=>padT+plotH*(1-(p-mn)/(mx-mn));
 ctx.clearRect(0,0,w,h);
 ctx.font='10px IBM Plex Mono';ctx.fillStyle='#5b6b8c';ctx.strokeStyle='rgba(29,42,68,.7)';ctx.lineWidth=1;
 for(let g=0;g<=4;g++){const p=mn+(mx-mn)*g/4,y=Y(p);ctx.beginPath();ctx.moveTo(8,y);ctx.lineTo(w-padR,y);ctx.stroke();ctx.fillText(fmt(p,0),w-padR+6,y+3)}
 if(S.guides&&S.tf!=='D'){
  ctx.fillStyle='rgba(228,85,247,.08)';ctx.fillRect(8,Y(sc.gap[1]),plotW,Y(sc.gap[0])-Y(sc.gap[1]));
  ctx.strokeStyle='rgba(228,85,247,.45)';ctx.setLineDash([5,4]);ctx.strokeRect(8,Y(sc.gap[1]),plotW,Y(sc.gap[0])-Y(sc.gap[1]));ctx.setLineDash([]);
  ctx.fillStyle='rgba(228,85,247,.8)';ctx.fillText('GAP '+fmt(sc.gap[0],0)+'–'+fmt(sc.gap[1],0),14,Y(sc.gap[1])+12);
  [[sc.gap[0],'#39c6ff','open'],[sc.low,'#3ddc84','low'],[sc.supply,'#ff5470','supply']].forEach(l=>{
   ctx.strokeStyle=l[1];ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(8,Y(l[0]));ctx.lineTo(w-padR,Y(l[0]));ctx.stroke();ctx.setLineDash([]);
   ctx.fillStyle=l[1];ctx.fillText(l[2],12,Y(l[0])-3)});
 }
 if(S.guides&&FEED.gex&&S.tf!=='D'){
  [[FEED.gex.call_wall_nq,'rgba(61,220,132,.6)','CALL WALL'],
   [FEED.gex.put_wall_nq,'rgba(255,84,112,.6)','PUT WALL'],
   [FEED.gex.flip_nq,'rgba(245,215,110,.75)','GAMMA FLIP']].forEach(l=>{
   if(l[0]==null)return;const y=Y(l[0]);if(y<padT||y>padT+plotH)return;
   ctx.strokeStyle=l[1];ctx.setLineDash([6,5]);ctx.lineWidth=1.2;
   ctx.beginPath();ctx.moveTo(8,y);ctx.lineTo(w-padR,y);ctx.stroke();ctx.setLineDash([]);ctx.lineWidth=1;
   ctx.fillStyle=l[1];ctx.fillText(l[2]+' '+fmt(l[0],0),14,y-4);});}
 const vmx=Math.max(...c.map(x=>x.v||1));
 c.forEach((x,i)=>{const bw=Math.max(1.5,plotW/N*.66);ctx.fillStyle=x.c>=x.o?'rgba(61,220,132,.35)':'rgba(255,84,112,.35)';
  const vh=volH*(x.v||1)/vmx;ctx.fillRect(X(i)-bw/2,h-padB-vh,bw,vh)});
 if(S.candles){c.forEach((x,i)=>{const bw=Math.max(1.5,plotW/N*.66),up=x.c>=x.o,col=up?'#3ddc84':'#ff5470';
  ctx.strokeStyle=col;ctx.beginPath();ctx.moveTo(X(i),Y(x.h));ctx.lineTo(X(i),Y(x.l));ctx.stroke();
  ctx.fillStyle=col;ctx.fillRect(X(i)-bw/2,Y(Math.max(x.o,x.c)),bw,Math.max(1,Math.abs(Y(x.o)-Y(x.c))))})}
 else{ctx.beginPath();c.forEach((x,i)=>i?ctx.lineTo(X(i),Y(x.c)):ctx.moveTo(X(i),Y(x.c)));
  ctx.strokeStyle='#39c6ff';ctx.lineWidth=2;ctx.shadowColor='rgba(57,198,255,.5)';ctx.shadowBlur=8;ctx.stroke();ctx.shadowBlur=0;ctx.lineWidth=1;
  ctx.lineTo(X(N-1),h-padB-volH);ctx.lineTo(X(0),h-padB-volH);ctx.closePath();
  const g=ctx.createLinearGradient(0,padT,0,h-padB);g.addColorStop(0,'rgba(57,198,255,.22)');g.addColorStop(1,'rgba(57,198,255,0)');ctx.fillStyle=g;ctx.fill()}
 const drawMA=(arr,col)=>{ctx.strokeStyle=col;ctx.lineWidth=1.6;ctx.beginPath();let st=false;
  arr.forEach((p,i)=>{if(p==null)return;st?ctx.lineTo(X(i),Y(p)):ctx.moveTo(X(i),Y(p));st=true});ctx.stroke();ctx.lineWidth=1};
 if(S.ma20)drawMA(sr.m20,'#e9edf6');if(S.ma200)drawMA(sr.m200,'#ff5470');if(S.vwap)drawMA(sr.vw,'#f5d76e');
 if(!effLive()&&S.live){const i=N-1,x=c[i],up=x.c>=x.o,col=up?'#3ddc84':'#ff5470';
  ctx.save();ctx.shadowColor=col;ctx.shadowBlur=14;ctx.strokeStyle=col;ctx.lineWidth=1.4;
  ctx.strokeRect(X(i)-Math.max(2,plotW/N*.4),Y(Math.max(x.o,x.c))-1,Math.max(4,plotW/N*.8),Math.max(2,Math.abs(Y(x.o)-Y(x.c)))+2);ctx.restore();}
 ctx.fillStyle='#5b6b8c';
 for(let i=0;i<N;i+=Math.ceil(N/6)){let lbl;
  if(c[i].t){lbl=new Date(c[i].t*1000).toLocaleString('en-US',{timeZone:'America/New_York',month:S.tf==='D'?'short':undefined,day:S.tf==='D'?'numeric':undefined,hour:S.tf==='D'?undefined:'2-digit',minute:S.tf==='D'?undefined:'2-digit',hour12:false})}
  else{let m=(S.simMin-(N-1-i)*sr.tfMin)%1440;if(m<0)m+=1440;lbl=fmtTime(m)}
  ctx.fillText(lbl,X(i)-16,h-6)}
 const last=c[N-1],up=last.c>=last.o,ly=Y(last.c);
 ctx.strokeStyle=up?'rgba(61,220,132,.5)':'rgba(255,84,112,.5)';ctx.setLineDash([2,4]);
 ctx.beginPath();ctx.moveTo(8,ly);ctx.lineTo(w-padR,ly);ctx.stroke();ctx.setLineDash([]);
 ctx.fillStyle=up?'#3ddc84':'#ff5470';ctx.fillRect(w-padR+2,ly-9,padR-4,18);
 if(tickFlash){ctx.fillStyle=tickFlash>0?'rgba(255,255,255,.35)':'rgba(0,0,0,.35)';ctx.fillRect(w-padR+2,ly-9,padR-4,18);tickFlash=0}
 ctx.fillStyle='#05070d';ctx.font='600 10px IBM Plex Mono';ctx.fillText(fmt(last.c,2),w-padR+6,ly+4);
 ctx.beginPath();ctx.arc(X(N-1),ly,3,0,7);ctx.fillStyle=up?'#3ddc84':'#ff5470';ctx.shadowColor=ctx.fillStyle;ctx.shadowBlur=10;ctx.fill();ctx.shadowBlur=0;
 $('#lastTag').textContent='LAST '+fmt(last.c,2)+' · '+(up?'▲':'▼');$('#lastTag').style.color=up?'var(--bull)':'var(--bear)';
 const tip=$('#tip');
 if(mouse&&mouse.x<w-padR&&mouse.y<h-padB){const i=clamp(Math.floor((mouse.x-8)/plotW*N),0,N-1),x=c[i];
  ctx.strokeStyle='rgba(143,160,189,.4)';ctx.setLineDash([4,4]);
  ctx.beginPath();ctx.moveTo(X(i),padT);ctx.lineTo(X(i),h-padB);ctx.stroke();
  ctx.beginPath();ctx.moveTo(8,mouse.y);ctx.lineTo(w-padR,mouse.y);ctx.stroke();ctx.setLineDash([]);
  const p=mn+(mx-mn)*(1-(mouse.y-padT)/plotH);
  tip.style.display='block';tip.innerHTML='O '+fmt(x.o,2)+' H '+fmt(x.h,2)+'<br>L '+fmt(x.l,2)+' C '+fmt(x.c,2)+'<br>V '+(x.v||0)+' · '+fmt(p,0);
  tip.style.left=clamp(mouse.x+14,4,w-150)+'px';tip.style.top=clamp(mouse.y-40,4,h-80)+'px';
 }else tip.style.display='none';
}
function drawSpark(cv,data,col){const{ctx,w,h}=sizeCanvas(cv,44);const mn=Math.min(...data),mx=Math.max(...data);
 const X=i=>w*i/(data.length-1),Y=p=>h-3-(h-6)*(p-mn)/((mx-mn)||1);
 ctx.clearRect(0,0,w,h);ctx.beginPath();data.forEach((p,i)=>i?ctx.lineTo(X(i),Y(p)):ctx.moveTo(X(i),Y(p)));
 ctx.strokeStyle=col;ctx.lineWidth=1.6;ctx.stroke();ctx.lineTo(w,h);ctx.lineTo(0,h);ctx.closePath();
 const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,col+'44');g.addColorStop(1,col+'00');ctx.fillStyle=g;ctx.fill()}

function renderTiles(){const sc=activeSC();
 const t=[['NQ / MNQ',sc.nq,2,(sc.nq-(FEED.levels?FEED.levels.prev:sc.gap[1]))/((FEED.levels?FEED.levels.prev:sc.gap[1])||1)*100],
  ['VXN · NASDAQ VOL',sc.vxn,2,sc.vxnD],['DXY',sc.dxy,2,sc.dxyD],['US 10Y',sc.y10,2,sc.y10D*100]];
 $('#tiles').innerHTML=t.map((x,i)=>{const cls=x[3]>0.001?'up':x[3]<-0.001?'dn':'fl';
  return '<div class="tile d'+(i+1)+'"><div class="sym">'+x[0]+'</div><div class="val">'+fmt(x[1],x[2])+(x[0]==='US 10Y'?'%':'')+'</div><div class="chg '+cls+'">'+(x[3]>0?'▲ +':'▼ ')+fmt(x[3],2)+(x[0]==='US 10Y'?' bp':'%')+'</div><canvas id="sp'+i+'"></canvas></div>'}).join('');
 t.forEach((x,i)=>{const col=x[0].indexOf('VXN')===0?'#e455f7':x[3]>=0?'#3ddc84':'#ff5470';
  const real=(i===0&&effLive()&&FEED.c5.length>2)?FEED.c5.slice(-70).map(x=>x.c):null;
  drawSpark($('#sp'+i),real&&real.length>2?real:genLine(x[1],x[3],70,31+i+seedSalt),col)});
 renderGauge();
}
function renderGauge(){const sc=activeSC();let g=$('#gaugeCard');
 if(!g){g=document.createElement('div');g.id='gaugeCard';g.className='card d2';g.style.marginTop='14px';
  g.innerHTML='<h3><span class="dot" style="background:var(--mag);box-shadow:0 0 8px var(--mag)"></span> Fear Gauge · VXN</h3><div class="gaugebox"><svg viewBox="0 0 220 132" width="230" id="gsvg"></svg><div class="gval" id="gval"></div><div class="gdelta" id="gdelta"></div><div class="gzones"><span style="color:var(--bull)">&lt;18 calm</span><span style="color:var(--amber)">18–26 elevated</span><span style="color:var(--bear)">26–30 hot</span><span style="color:var(--mag)">30+ extreme</span></div></div>';
  $('#tab-macro').insertBefore(g,$('#tab-macro').children[1]);
  const svg=$('#gsvg'),cx=110,cy=110,r=86;
  const pt=(a,rr)=>[cx+rr*Math.cos(a),cy+rr*Math.sin(a)];
  const arc=(v0,v1,col)=>{const a0=Math.PI+(v0/40)*Math.PI,a1=Math.PI+(v1/40)*Math.PI;
   const p0=pt(a0,r),p1=pt(a1,r);
   return '<path d="M '+p0[0]+' '+p0[1]+' A '+r+' '+r+' 0 0 1 '+p1[0]+' '+p1[1]+'" stroke="'+col+'" stroke-width="15" fill="none" opacity=".85"/>'};
  let s=arc(0,18,'#3ddc84')+arc(18,26,'#ffb020')+arc(26,30,'#ff5470')+arc(30,40,'#e455f7');
  [0,10,20,30,40].forEach(v=>{const a=Math.PI+(v/40)*Math.PI;const p=pt(a,r+15);
   s+='<text x="'+p[0]+'" y="'+(p[1]+3)+'" fill="#5b6b8c" font-size="9" font-family="IBM Plex Mono" text-anchor="middle">'+v+'</text>'});
  s+='<g id="needle"><line x1="110" y1="110" x2="34" y2="110" stroke="#e9edf6" stroke-width="3" stroke-linecap="round"/><circle cx="110" cy="110" r="6" fill="#e9edf6"/></g>';
  svg.innerHTML=s;}
 $('#needle').style.transform='rotate('+clamp(sc.vxn,0,40)/40*180+'deg)';
 $('#gval').textContent=fmt(sc.vxn,2);$('#gval').style.color=sc.vxn>=30?'var(--mag)':sc.vxn>=26?'var(--bear)':sc.vxn>=18?'var(--amber)':'var(--bull)';
 $('#gdelta').textContent=(sc.vxnD>=0?'▲ +':'▼ ')+fmt(sc.vxnD,2)+'% today';
 $('#gdelta').className='gdelta '+(sc.vxnD>=0?'dn':'up');
}

function renderGex(){let g=$('#gexCard');
 if(!g){g=document.createElement('div');g.id='gexCard';g.className='card d3';g.style.marginTop='14px';
  g.innerHTML='<h3><span class="dot" style="background:var(--gold);box-shadow:0 0 8px var(--gold)"></span> Dealer GEX · QQQ→NQ <span class="wirestat sim" id="gexStat">…</span></h3><div id="gexBody"></div>';
  $('#tab-macro').insertBefore(g,$('#tab-macro').children[2]||null);}
 const stt=$('#gexStat'),body=$('#gexBody');if(!body)return;
 const G=FEED.gex;
 if(!G){stt.className='wirestat sim';stt.textContent='GEX OFFLINE';
  body.innerHTML='<div class="feedlines"><span class="bad">● No GEX — '+(FEED.gexErr?('API: '+esc(FEED.gexErr)):'add FLASHALPHA_KEY to .streamlit/secrets.toml')+'. Dashboard unaffected.</span></div>';return;}
 stt.className='wirestat';stt.textContent='GEX LIVE · '+ageStr(G.ts)+' AGO';
 if(G.flip_nq==null&&G.call_wall_nq==null&&G.put_wall_nq==null){
  body.innerHTML='<div class="feedlines"><span class="bad">● GEX connected but fields unmapped. Send me these keys: '+esc((G.keys||[]).join(', '))+'</span></div>';return;}
 const neg=String(G.regime||'').toLowerCase().indexOf('neg')>=0;
 const rows=[['GAMMA FLIP (0-GEX)',G.flip_nq],['CALL WALL (RESIST)',G.call_wall_nq],['PUT WALL (SUPPORT)',G.put_wall_nq]];
 body.innerHTML='<div class="trace" style="margin:2px 0 8px">'
  +'<span class="tr '+(neg?'block':'ok')+'">'+(neg?'NEGATIVE GEX · VOL AMPLIFIED':'POSITIVE GEX · VOL DAMPED')+'</span>'
  +(G.net_gex!=null?'<span class="tr info">net '+fmt(G.net_gex,0)+'</span>':'')
  +(G.ratio?'<span class="tr info">QQQ→NQ ×'+fmt(G.ratio,2)+'</span>':'')+'</div>'
  +'<div class="wtable">'+rows.map(r=>'<div class="wrow" style="grid-template-columns:1fr 90px"><span style="color:var(--mut)">'+r[0]+'</span><span class="pp" style="color:var(--cyan)">'+(r[1]!=null?fmt(r[1],0):'—')+'</span></div>').join('')+'</div>'
  +'<div class="regime" style="margin-top:10px"><b>'+(neg?'TREND / AMPLIFIED DAY.':'MEAN-REVERSION FRIENDLY.')+'</b> '
  +(neg?'Dealers chase moves — fades get run over. 1 MNQ, 25-pt stops, protect the $500 DLL; retests only, never the hole.'
       :'Dealers dampen moves — pullbacks to the 20/200 MA near the put wall are your A+ mean-rev entries after 10:00.')
  +' Levels drawn on chart as dashed lines.</div>';}

let newsF='all',newsQ='';
function renderNews(){const sc=activeSC();
 let items=effLive()?[]:sc.news.slice();
 if(effLive()){const d=(sc.nq-(FEED.levels?FEED.levels.prev:sc.gap[1]))/((FEED.levels?FEED.levels.prev:sc.gap[1])||1)*100;
  items.unshift({t:new Date(FEED.ts*1000).toLocaleTimeString('en-US',{timeZone:'America/New_York',hour:'2-digit',minute:'2-digit',hour12:false}),
   tag:'DATA',imp:'high',txt:FEED.contract+' last '+fmt(sc.nq,2)+' ('+(d>=0?'+':'')+fmt(d,2)+'% vs prior close) · Yahoo delayed feed.',sub:'real quote · '+FEED.c5.length+' candles'});
  if(FEED.cal&&FEED.cal.events){FEED.cal.events.forEach(ev=>{items.push({t:fmtTime(ev.min),tag:'DATA',
   imp:ev.impact==='High'?'high':ev.impact==='Medium'?'med':'low',
   txt:ev.title+(ev.actual?' — actual '+ev.actual+' vs '+(ev.forecast||'—')+' est · '+ev.tag
     :' — pending · est '+(ev.forecast||'—')+' · prior '+(ev.previous||'—')),
   sub:'forex factory calendar · '+ev.impact.toUpperCase()+' impact'});});}
 }
 if(wireLive()){FEED.news.slice(0,4).forEach(n=>{items.push({t:ageStr(n.ts)+' ago',tag:'TECH',imp:n.imp,txt:n.hl,sub:n.src+' · open in Tech News -2'});});}
 items=items.filter(n=>(newsF==='all'||n.imp===newsF||n.tag===newsF)&&n.txt.toLowerCase().includes(newsQ));
 $('#newsList').innerHTML=items.length?items.map((n,i)=>'<div class="news" style="animation-delay:'+(i*.04)+'s"><span class="t">'+esc(n.t)+'</span><div class="txt">'+esc(n.txt)+'<small>'+esc(n.tag)+' · '+esc(n.sub)+'</small></div><span class="imp '+n.imp+'">'+n.imp.toUpperCase()+'</span></div>').join(''):'<div class="news"><span class="t">—</span><div class="txt">No items match this filter.</div><span class="imp low">EMPTY</span></div>';
}
function renderCal(){const el=$('#calList');if(!el)return;
 const c=FEED.cal,cst=$('#calStat'),ai=$('#calAi');
 if(!c||!c.events.length){cst.className='wirestat sim';cst.textContent='CAL DOWN';
  el.innerHTML='<div class="news"><span class="t">—</span><div class="txt">Calendar feed unavailable (FF allows 2 pulls / 5 min — retries automatically).</div><span class="imp low">OFF</span></div>';
  ai.innerHTML='';return}
 cst.className='wirestat';cst.textContent='CAL LIVE · FOREX FACTORY · '+ageStr(c.ts)+' AGO';
 el.innerHTML=c.events.map(e=>{const ic=e.impact==='High'?'high':e.impact==='Medium'?'med':'low';
  return '<div class="news"><span class="t">'+fmtTime(e.min)+'</span><div class="txt">'+esc(e.title)
   +'<small>A '+(e.actual?esc(e.actual):'—')+' · F '+esc(e.forecast||'—')+' · P '+esc(e.previous||'—')
   +' · '+esc(e.tag)+'</small></div><span class="imp '+ic+'">'+e.impact.toUpperCase()+'</span></div>'}).join('');
 ai.innerHTML=FEED.calai
  ?'<b>🧠 AI DECODER · CONTEXT, NOT A SIGNAL:</b><br>'+esc(FEED.calai).replace(/\n/g,'<br>')
  :'<b>🧠 AI DECODER:</b> '+(c.events.some(e=>e.actual)
    ?'numbers are in — interpretation pending (check OPENAI_API_KEY in .streamlit/secrets.toml).'
    :'armed — fires once when the first actual lands. Numbers + tags above work without a key.');}

/* ---------- v3.5 VOICE CO-PILOT ---------- */
const COP={armed:false,queue:[],lastSpeak:0,log:[],prev:null,listening:false,rec:null};
function vSupported(){return 'speechSynthesis' in window}
function copilotLog(text,prio){COP.log.unshift({t:new Date().toLocaleTimeString('en-US',{timeZone:'America/New_York',hour12:false}),text,prio});
 if(COP.log.length>40)COP.log.length=40;renderCopLog()}
function renderCopLog(){const el=$('#copLog');if(!el)return;
 el.innerHTML=COP.log.length?COP.log.map(l=>'<div class="crow'+(l.prio===3?' crit':l.prio===0?' you':'')+'"><span>'+esc(l.t)+'</span><span>'+esc(l.text)+'</span></div>').join('')
 :'<div class="crow"><span>—</span><span>Callouts will appear here.</span></div>'}
function copilotPill(){const p=$('#copilotPill'),st=$('#copStat'),w=$('#copWave');
 const speaking=vSupported()&&speechSynthesis.speaking;
 let txt,cls;
 if(!vSupported()){txt='🎙 N/A';cls='pill'}
 else if(!S.sound||!S.voice){txt='🎙 OFF';cls='pill'}
 else if(!COP.armed){txt='🎙 CLICK TO ARM';cls='pill warn'}
 else if(COP.listening){txt='🎙 LISTENING';cls='pill data'}
 else if(speaking){txt='🎙 SPEAKING';cls='pill live'}
 else{txt='🎙 ARMED';cls='pill live'}
 if(p){p.textContent=txt;p.className=cls}
 if(st){st.className='wirestat'+(vSupported()&&S.voice&&S.sound&&COP.armed?'':' sim');
  st.textContent=vSupported()?(COP.armed?'BROWSER TTS · ARMED':'BROWSER TTS · CLICK TO ARM'):'TTS UNSUPPORTED'}
 if(w)w.classList.toggle('on',speaking);
 const ab=$('#askBtn');if(ab)ab.classList.toggle('mic-on',COP.listening)}
function armVoice(){if(COP.armed||!vSupported())return;COP.armed=true;
 try{speechSynthesis.getVoices()}catch(e){}
 copilotLog('Voice armed — callouts live.',1);copilotPill()}
function say(text,prio){
 if(!S.sound||!S.voice||!vSupported()||!COP.armed)return;
 const min=S.vVerb==='critical'?3:S.vVerb==='standard'?2:1;
 if(prio<min)return;
 COP.queue.push({text,prio,ts:Date.now()/1000});
 COP.queue.sort((a,b)=>b.prio-a.prio||a.ts-b.ts);
 if(COP.queue.length>6)COP.queue.length=6;
 pumpSpeech()}
function pumpSpeech(){
 if(!vSupported()||speechSynthesis.speaking||!COP.queue.length)return;
 const now=Date.now()/1000;
 COP.queue=COP.queue.filter(q=>q.prio===3||now-q.ts<45);
 const idx=COP.queue.findIndex(q=>q.prio===3||now-COP.lastSpeak>=S.vCool);
 if(idx<0)return;
 const q=COP.queue.splice(idx,1)[0];
 const u=new SpeechSynthesisUtterance(q.text);
 u.rate=S.vRate;u.volume=S.vVol;u.pitch=S.vPitch;
 const vs=speechSynthesis.getVoices();
 const v=vs.find(x=>x.name===S.vName)||vs.find(x=>/en[-_]US/i.test(x.lang))||vs[0];
 if(v)u.voice=v;
 u.onend=function(){copilotPill();setTimeout(pumpSpeech,150)};
 u.onerror=function(){copilotPill();setTimeout(pumpSpeech,150)};
 COP.lastSpeak=now;
 try{speechSynthesis.speak(u)}catch(e){}
 copilotLog(q.text,q.prio);copilotPill()}
function copilotScan(){
 if(!vSupported())return;
 const e=engine(),v=verdict(),lk=newsLock(),nw=newsWarn();
 const dll=S.pnl<=0?Math.min(500,-S.pnl):0;
 const dllBand=dll>=500?3:dll>=400?2:dll>=250?1:0;
 const dtp=S.pnl>=750?3:S.pnl>=600?2:S.pnl>=375?1:0;
 const used=S.bullets.filter(Boolean).length;
 const pre=S.guard&&S.simMin<600;
 const calSig=FEED.cal?FEED.cal.events.filter(x=>x.actual).map(x=>x.title+':'+x.actual).join('|'):'';
 const cur={tier:e.tier,lock:lk?lk.title+lk.min:'',pre,used,dllBand,dtpBand,sq:e.squeeze,calSig,ai:FEED.calai||'',
  gex:FEED.gex?(String(FEED.gex.regime||'').toLowerCase().indexOf('neg')>=0?'neg':'pos'):'off'};
 const p=COP.prev;
 if(p){
  if(cur.lock&&cur.lock!==p.lock){const ev=newsLock();say('News lockout. '+ev.title+' at '+fmtTime(ev.min)+'. No entries until '+fmtTime(ev.min+10)+'.',3)}
  if(!cur.lock&&p.lock)say('Lockout clear. Trade the structure, not the spike.',3);
  if(p.pre&&!cur.pre){let m="Ten o'clock. Guard lifted. Rules on.";if(nw)m+=' '+nw.title+' on the wire. Let the first five minute candle close.';say(m,3)}
  if(cur.gex!==p.gex&&cur.gex!=='off')say(cur.gex==='pos'?'Gamma positive. Dealers dampening vol. Mean reversion on the table.':'Gamma negative. Dealers amplifying vol. No fades. One micro, twenty five point stops.',2);
  if(cur.tier!==p.tier)say('Fear tier '+cur.tier+'. '+TIER_NAMES[cur.tier].split(' ').slice(1).join(' ')+'. Shorts '+v.shortP+'. Longs '+v.longP+'.',2);
  if(cur.used>p.used)say(cur.used>=2?'Both bullets spent. Observe only.':'Bullet '+cur.used+' spent. '+(2-cur.used)+' left.',cur.used>=2?3:2);
  if(cur.dllBand>p.dllBand)say(cur.dllBand===3?'Daily loss limit hit. Session locked. Close the charts.':cur.dllBand===2?'Daily loss at '+dll+' of 500 dollars. Stand down unless A plus.':'Daily loss at '+dll+' of 500 dollars. Halfway. Tighten up.',cur.dllBand===3?3:2);
  if(cur.dtpBand>p.dtpBand)say(cur.dtpBand===3?'Daily take profit hit. Session locked. Well done. Stop trading.':'Profit at '+S.pnl+' of 750 dollars. Protect it.',cur.dtpBand===3?3:2);
  if(cur.sq&&!p.sq&&cur.tier>=1)say('Squeeze risk. Yields and dollar both soft. Do not chase lows.',2);
  if(cur.calSig!==p.calSig){const old=new Set(p.calSig.split('|'));
   FEED.cal.events.filter(x=>x.actual&&!old.has(x.title+':'+x.actual)).forEach(x=>{say(x.title+' actual '+x.actual+' versus '+(x.forecast||'—')+' expected. '+x.tag.toLowerCase()+'.',2)})}
  if(S.vReadAI&&cur.ai&&cur.ai!==p.ai)say('Decoder read. '+cur.ai.replace(/\n/g,' ').slice(0,420),2);
 }
 COP.prev=cur}
function deskRead(){const v=verdict();const dll=Math.max(0,-S.pnl),dtp=Math.max(0,S.pnl),nx=nextRelease();
 say(v.title+'. Shorts '+v.shortP+'. Longs '+v.longP+'. Size '+(S.stop>25?1:S.ct)+' micro, stop '+S.stop+' points. '
  +(2-S.bullets.filter(Boolean).length)+' bullets left. Loss '+dll+' of 500. Profit '+dtp+' of 750.'
  +(nx?' Next release '+nx.title+' at '+fmtTime(nx.min)+'.':''),3)}
function fillVoices(){const sel=$('#voiceSel');if(!sel||!vSupported())return;const vs=speechSynthesis.getVoices();
 sel.innerHTML=vs.length?vs.map(v=>'<option value="'+esc(v.name)+'">'+esc(v.name)+' · '+esc(v.lang)+'</option>').join(''):'<option value="">System default</option>';
 if(S.vName&&vs.some(v=>v.name===S.vName))sel.value=S.vName;else if(vs.length){S.vName=sel.value}}
function askDash(){const SR=window.SpeechRecognition||window.webkitSpeechRecognition;
 if(!SR){toast('Speech recognition needs Chrome or Edge.');return}
 if(COP.listening){try{COP.rec.stop()}catch(e){}return}
 const r=new SR();COP.rec=r;r.lang='en-US';r.interimResults=false;r.maxAlternatives=1;
 COP.listening=true;copilotPill();toast('Listening… try: status, DLL, bullets, next release, desk read');
 r.onresult=function(ev){answerDash(ev.results[0][0].transcript.toLowerCase())};
 r.onend=function(){COP.listening=false;copilotPill()};
 r.onerror=function(){COP.listening=false;copilotPill()};
 try{r.start()}catch(e){COP.listening=false;copilotPill()}}
function answerDash(t){copilotLog('YOU: '+t,0);
 const e=engine(),dll=Math.max(0,-S.pnl),dtp=Math.max(0,S.pnl),used=S.bullets.filter(Boolean).length,nx=nextRelease(),lk=newsLock();let m;
 if(/dll|loss|drawdown/.test(t))m='Daily loss '+dll+' of 500 dollars.'+(dll>=500?' Limit hit. Locked.':'');
 else if(/dtp|profit|target/.test(t))m='Profit '+dtp+' of 750 dollars.'+(dtp>=750?' Target hit. Locked.':'');
 else if(/bullet|trades left|how many/.test(t))m=(2-used)+' bullets left.'+(used>=2?' Observe only.':'');
 else if(/next|release|calendar|data/.test(t))m=nx?('Next release '+nx.title+' at '+fmtTime(nx.min)+'.'):'No more high or medium impact releases today.';
 else if(/lock|news/.test(t))m=lk?('News lockout active until '+fmtTime(lk.min+10)+'.'):'No news lockout active.';
 else if(/desk|read|brief|summary/.test(t)){deskRead();return}
 else if(/mute|quiet|silence/.test(t)){S.sound=false;$('#soundBtn').textContent='🔇';try{speechSynthesis.cancel()}catch(e){}persist();copilotPill();toast('Muted.');return}
 else if(/tier|status|fear|vxn/.test(t))m='Tier '+e.tier+', '+TIER_NAMES[e.tier]+'. VXN '+fmt(e.v,1)+', delta '+fmt(e.d,1)+' percent. Shorts '+verdict().shortP+'.';
 else m='I heard: '+t+'. Try: status, DLL, bullets, next release, desk read, or mute.';
 say(m,3)}

/* ---------- v3.4 LIVE REGIME ---------- */
function liveRegime(){
 const sc=activeSC(),e=engine();
 const nqPrev=(FEED.levels?FEED.levels.prev:sc.gap[1])||1;
 const nqD=(sc.nq-nqPrev)/nqPrev*100;
 const bp=sc.y10D*100;
 const esD=FEED.im.ESd!=null?FEED.im.ESd:null;
 const gcD=FEED.im.GCd!=null?FEED.im.GCd:null;
 const clD=FEED.im.CLd!=null?FEED.im.CLd:null;
 const btcD=FEED.im.BTCd!=null?FEED.im.BTCd:null;
 let head;
 if(e.tier===3)head='CAPITULATION TAPE — LATE SHORTS GET SQUEEZED HERE.';
 else if(e.tier===2&&e.squeeze)head='VOL SPIKE + SQUEEZE FUEL — SHORT RETESTS, NEVER THE HOLE.';
 else if(e.tier===2)head='VOL SPIKE CONFIRMING DOWNSIDE — RETESTS ONLY, 1 MNQ.';
 else if(sc.vxnD<=-4&&nqD>0)head='VOL CRUSH — SHORTS COVERING. DO NOT FADE STRENGTH.';
 else if(e.tier===1&&(sc.dxyD>0||sc.y10D>0)&&nqD<0)head='DISTRIBUTION — DOLLAR / YIELDS PRESSURING THE TAPE.';
 else if(e.tier===1)head='FEAR BUILDING — WATCH WHETHER THE TAPE CONFIRMS IT.';
 else head='CALM GRIND — PULLBACKS WITH THE 200 MA ARE THE A+ ENTRIES.';
 const s1='NQ '+(nqD>=0?'+':'')+fmt(nqD,2)+'% vs prior close with VXN '+fmt(sc.vxn,2)+' ('+(sc.vxnD>=0?'+':'')+fmt(sc.vxnD,2)+'%) — '
  +(sc.vxnD>1&&nqD<0?'fear rising with the tape: downside momentum confirmed.'
   :sc.vxnD<-1&&nqD>0?'fear unwinding into strength: covering, not fresh conviction.'
   :'vol quiet relative to price: structure over emotion.');
 const s2='10Y '+(bp>=0?'+':'')+fmt(bp,1)+'bp and DXY '+(sc.dxyD>=0?'+':'')+fmt(sc.dxyD,2)+'% — '
  +(sc.y10D<0&&sc.dxyD<0?'both soft: squeeze fuel stays on the table.'
   :sc.dxyD>0&&sc.y10D>0?'dollar bid and yields up: a genuine headwind for NQ longs.'
   :'macro mixed: no clean tailwind either way.');
 const parts=[];
 if(esD!=null){const lead=esD-nqD;
  parts.push('ES '+(esD>=0?'+':'')+fmt(esD,2)+'% '+(Math.abs(lead)<0.15?'tracking NQ':lead>0?'leading NQ by '+fmt(lead,2)+'pp':'lagging NQ by '+fmt(-lead,2)+'pp (tech-specific move)'));}
 if(gcD!=null)parts.push('gold '+(gcD>=0?'+':'')+fmt(gcD,2)+'% ('+(gcD>0.25?'haven bid present':'no haven bid')+')');
 if(btcD!=null)parts.push('BTC '+(btcD>=0?'+':'')+fmt(btcD,2)+'% ('+(btcD<-1?'risk appetite fading':btcD>1?'risk appetite firm':'flat')+')');
 if(clD!=null)parts.push('crude '+(clD>=0?'+':'')+fmt(clD,2)+'%');
 const cross=parts.length?parts.join(' · '):'cross-asset quotes unavailable this poll';
 const rk=[['ES',FEED.corr.ES],['VXN',FEED.corr.VXN],['DXY',FEED.corr.DXY],['10Y',FEED.corr['10Y']]];
 const rtxt=rk.filter(r=>r[1]!=null).map(r=>'ρ'+r[0]+' '+(r[1]>=0?'+':'')+r[1].toFixed(2)).join(' · ');
 const rho=rtxt?('ρ60d to NQ: '+rtxt):'ρ60d: insufficient overlapping history yet';
 const act=e.tier===3?'No new shorts at the lows. Longs only after a flush & reclaim close.'
  :e.tier===2?'Shorts on retests of the gap/open only — 1 MNQ, 25-pt stops, never the spike candle.'
  :e.tier===1?'Short pullbacks aligned with the 200 MA; no chasing breaks.'
  :'Trade pullbacks with the trend; daily S/R first.';
 const mr=S.meanRev?' Mean-reversion weeks: prefer flush-&-reclaim longs at the session low.':'';
 const chips=[['NQ',nqD,'%'],['VXN Δ',sc.vxnD,'%'],['DXY',sc.dxyD,'%'],['10Y',bp,'bp'],['ES',esD,'%'],['GC',gcD,'%'],['CL',clD,'%'],['BTC',btcD,'%']]
  .filter(c=>c[1]!=null)
  .map(c=>'<span class="tr info" style="color:'+(c[1]>=0?'var(--bull)':'var(--bear)')+'">'+c[0]+' '+(c[1]>=0?'+':'')+fmt(c[1],c[3]==='bp'?1:2)+c[3]+'</span>').join('');
 const ts=new Date().toLocaleTimeString('en-US',{timeZone:'America/New_York',hour12:false});
 const age=Math.max(0,Math.round(Date.now()/1000-FEED.ts));
 return '<span style="font-family:var(--mono);font-size:10px;color:var(--dim)">LIVE COMPUTED READ · '+ts+' ET · INPUTS '+age+'S OLD · RULES-BASED FROM DELAYED YAHOO DATA (NOT AI)</span><br>'
  +'<b>'+head+'</b> '+s1+' '+s2
  +'<br><span style="color:var(--mut)">'+cross+' · '+rho+'</span>'
  +'<div class="trace" style="margin-top:10px">'+chips+'</div>'
  +'<div style="margin-top:10px"><b style="color:var(--gold)">ACTION:</b> '+act+mr+' <span style="color:var(--dim)">2 bullets · $500 DLL · $750 DTP · 10:00 guard.</span></div>';
}
function renderInter(){const sc=activeSC();const live=effLive();
 const prev=(FEED.levels?FEED.levels.prev:sc.gap[1])||1;
 const rows=[['NQ',sc.nq,(sc.nq-prev)/prev*100,1,null],['ES',sc.im.ES,sc.im.ESd,sc.corr.ES,'ES'],
  ['VXN',sc.vxn,sc.vxnD,sc.corr.VXN,'VXN'],['DXY',sc.dxy,sc.dxyD,sc.corr.DXY,'DXY'],
  ['10Y',sc.y10,sc.y10D*100,sc.corr['10Y'],'10Y'],['GOLD',sc.im.GC,sc.im.GCd,sc.corr.GC,'GC'],
  ['CRUDE',sc.im.CL,sc.im.CLd,sc.corr.CL,'CL'],['BTC',sc.im.BTC,sc.im.BTCd,sc.corr.BTC,'BTC']];
 const st=$('#imStat');if(st){st.className='wirestat'+(live?'':' sim');
  st.textContent=live?'LIVE · YAHOO DELAYED ~10–15M · ρ = 60D DAILY RETURNS':'SIM CONTEXT · STATIC SCENARIO NUMBERS';}
 $('#imGrid').innerHTML=rows.map(r=>{const c=r[3],col=c>=0?'var(--bull)':'var(--bear)';
  const real=live&&r[4]&&FEED.corr&&FEED.corr[r[4]]!=null;
  const lbl=r[4]==null?'ρ ':(real?'ρ60d ':'ρsim ');
  return '<div class="im"><div class="sym">'+r[0]+'</div><div class="val '+(r[2]>=0?'up':'dn')+'">'+fmt(r[1],r[0]==='BTC'?0:2)+'</div><div class="chg '+(r[2]>=0?'up':'dn')+'" style="font-family:var(--mono);font-size:11px">'+(r[2]>=0?'+':'')+fmt(r[2],2)+'%</div><div class="corr"><div class="bar"><i style="width:'+Math.abs(c)*100+'%;background:'+col+'"></i></div><small>'+lbl+(c>=0?'+':'')+c.toFixed(2)+' to NQ</small></div></div>'}).join('');
 $('#regime').innerHTML=live?liveRegime():('<span style="font-family:var(--mono);font-size:10px;color:var(--dim)">SIM SCENARIO CONTEXT (not a live read):</span><br>'+sc.regime);
}
function calcPts(it){const sc=activeSC();
 const sign=it.sent==='bull'?1:it.sent==='bear'?-1:0;
 if(!sign)return 0;
 const w=Math.max(2,...(it.tk||[]).map(tk=>NDXW[tk]||(tk==='NQ'?7:tk==='SEMIS'?6:3)));
 return Math.round(sc.nq*w/100*((it.strength||1)*0.6)/100)*sign}
function techItems(){
 if(wireLive())return FEED.news.map(n=>Object.assign({},n,{pts:calcPts(n),live:true}));
 return SC[S.scenario].tech.map((n,i)=>Object.assign({},n,{id:'sim:'+S.scenario+':'+i,
  ts:new Date('2026-12-22T'+n.t+':00-05:00').getTime()/1000,strength:1,live:false}))}
function contrib(tk){const sc=activeSC();const w=NDXW[tk]||0;const c=sc.watch[tk]?sc.watch[tk][1]:0;
 return Math.round(sc.nq*w/100*c/100)}
function renderTech(){const sc=activeSC();
 if(lastTechSc!==S.scenario){techTk=null;techSrc='all';lastTechSc=S.scenario}
 const wl=wireLive();
 const ws=$('#wireStat');
 ws.className='wirestat'+(wl?'':' sim');
 ws.textContent=wl?('LIVE WIRE · '+FEED.news.length+' items · '+ageStr(FEED.newsTs)+' ago'):'SIM CONTEXT · wire unavailable';
 $('#techWatch').innerHTML=Object.keys(sc.watch).map(tk=>{const w=sc.watch[tk];
  return '<div class="wchip'+(techTk===tk?' on':'')+'" data-wtk="'+tk+'"><div class="tk">'+tk+'</div><div class="px">'+fmt(w[0],2)+'</div><div class="cg '+(w[1]>=0?'up':'dn')+'">'+(w[1]>=0?'+':'')+fmt(w[1],1)+'%</div></div>'}).join('');
 let items=techItems();
 const srcs=Array.from(new Set(items.map(n=>n.src))).sort();
 const sel=$('#techSrc');
 sel.innerHTML='<option value="all">All sources ('+srcs.length+')</option>'+srcs.map(s=>'<option value="'+esc(s)+'">'+esc(s)+'</option>').join('');
 sel.value=srcs.includes(techSrc)?techSrc:'all';techSrc=sel.value;
 items=items.filter(n=>{
  if(techTk&&(n.tk||[]).indexOf(techTk)<0)return false;
  if(techSrc!=='all'&&n.src!==techSrc)return false;
  if(techF==='fresh'&&!(Date.now()/1000-n.ts<86400))return false;
  if(techF==='high'&&n.imp!=='high')return false;
  if(techF==='bull'&&n.sent!=='bull')return false;
  if(techF==='bear'&&n.sent!=='bear')return false;
  if(techF==='saved'&&!saved[n.id])return false;
  if(techQ&&(n.hl+' '+(n.sum||'')+' '+(n.tk||[]).join(' ')).toLowerCase().indexOf(techQ)<0)return false;
  return true});
 const impR={high:0,med:1,low:2};
 if(techSort==='new')items.sort((a,b)=>b.ts-a.ts);
 if(techSort==='imp')items.sort((a,b)=>impR[a.imp]-impR[b.imp]||b.ts-a.ts);
 if(techSort==='pts')items.sort((a,b)=>Math.abs(b.pts)-Math.abs(a.pts));
 const all=techItems();const nb=all.filter(n=>n.sent==='bull').length,nn=all.filter(n=>n.sent==='neut').length,ns=all.filter(n=>n.sent==='bear').length;
 const tot=Math.max(1,all.length);
 $('#sentBar').innerHTML='<i class="sb" style="width:'+(nb/tot*100)+'%"></i><i class="sn" style="width:'+(nn/tot*100)+'%"></i><i class="sr" style="width:'+(ns/tot*100)+'%"></i>';
 $('#sentBull').innerHTML='<span class="up">▲ '+nb+' bullish</span>';
 $('#sentNeut').textContent=nn+' neutral';
 $('#sentBear').innerHTML='<span class="dn">'+ns+' bearish ▼</span>';
 const scSaved=Object.keys(saved).filter(k=>saved[k]).length;
 $('#savedCt').textContent=scSaved?('('+scSaved+')'):'';
 let drag=0;Object.keys(sc.watch).forEach(tk=>{drag+=contrib(tk)});
 const dEl=$('#techDrag');dEl.textContent='MEGA-CAP TAPE: '+(drag>=0?'+':'')+drag+' pts NQ';
 dEl.style.color=drag>=0?'var(--bull)':'var(--bear)';
 const now=Date.now()/1000;
 $('#techList').innerHTML=items.length?items.map((n,i)=>{
  const pcls=n.pts>0?'pos':n.pts<0?'neg':'zero';
  const scls=n.sent==='bull'?'bull':n.sent==='bear'?'bear':'neut';
  const stxt=n.sent==='bull'?'BULL':n.sent==='bear'?'BEAR':'NEUT';
  const fresh=n.live&&(now-n.ts<6*3600);
  const link=n.link||'';
  return '<div class="tcard'+(fresh?' fresh':'')+'" style="animation-delay:'+Math.min(i*.03,.4)+'s"><div class="th"><span class="tt">'+ageStr(n.ts)+' ago</span><div class="hl" data-link="'+esc(link)+'">'+esc(n.hl)+(link?'<span class="ext">↗</span>':'')+'</div><button class="star'+(saved[n.id]?' on':'')+'" data-star="'+esc(n.id)+'" title="Save headline">'+(saved[n.id]?'★':'☆')+'</button></div><div class="sum">'+esc(n.sum||'')+'</div><div class="meta"><span class="src">'+esc(n.src)+'</span><span class="imp '+n.imp+'">'+n.imp.toUpperCase()+'</span><span class="sbadge '+scls+'">'+stxt+(n.live?' · AUTO':'')+'</span><span class="pts '+pcls+'">'+(n.pts>0?'+':'')+n.pts+' pts NQ est</span>'+(n.tk||[]).map(tk=>'<button class="tkchip" data-tk="'+esc(tk)+'">'+esc(tk)+'</button>').join('')+'</div></div>'}).join('')
 :'<div class="tcard"><div class="th"><span class="tt">—</span><div class="hl">No headlines match this filter.</div></div><div class="sum">Clear a chip, the ticker, or the search — or hit "Refresh feed + wire" above.</div></div>';
 const rows=Object.keys(NDXW).map(tk=>({tk,w:NDXW[tk],c:sc.watch[tk][1],p:contrib(tk)}));
 const mx=Math.max(1,...rows.map(r=>Math.abs(r.p)));
 rows.sort((a,b)=>a.p-b.p);
 $('#techWeights').innerHTML=rows.map(r=>'<div class="wrow"><span style="color:var(--cyan)">'+r.tk+'</span><span style="color:var(--dim)">'+fmt(r.w,1)+'%</span><span class="'+(r.c>=0?'up':'dn')+'">'+(r.c>=0?'+':'')+fmt(r.c,1)+'%</span><span class="bar"><i style="width:'+(Math.abs(r.p)/mx*100)+'%;background:'+(r.p>=0?'var(--bull)':'var(--bear)')+'"></i></span><span class="pp '+(r.p>=0?'up':'dn')+'">'+(r.p>=0?'+':'')+r.p+' pts</span></div>').join('');
 const worst=rows[0],best=rows[rows.length-1];
 $('#techNote').innerHTML='<b>DESK READ:</b> '+worst.tk+' biggest drag ('+worst.p+' pts), '+best.tk+' biggest lift ('+(best.p>=0?'+':'')+best.p+' pts). Net ≈ '+(drag>=0?'+':'')+drag+' pts on NQ — '+(drag<0?'tech tape confirms downside; retests, not chases.':'tech tape lifting; do not fade strength.')+(wl?' <b>Headlines live via RSS; sentiment/impact/pts are keyword estimates — read the article before acting.</b>':' <b>Sim context only — wire unreachable.</b>');
}
function fmtTime(m){const h=Math.floor(m/60),mm=m%60;return String(h).padStart(2,'0')+':'+String(mm).padStart(2,'0')}
function renderRisk(){$('#stopIn').value=S.stop;$('#ctIn').value=S.ct;$('#pnlIn').value=S.pnl;
 $('#sizeNote').textContent=(S.stop>25?1:S.ct)+' MNQ'+(S.stop>25?' (auto)':'');
 $('#b0').classList.toggle('used',S.bullets[0]);$('#b1').classList.toggle('used',S.bullets[1]);
 $('#bulletNote').textContent=(2-S.bullets.filter(Boolean).length)+' left';
 const dll=clamp(-S.pnl,0,500),dtp=clamp(S.pnl,0,750);
 $('#dllBar').style.width=(dll/500*100)+'%';$('#dtpBar').style.width=(dtp/750*100)+'%';
 $('#dllTxt').textContent='−$'+dll;$('#dtpTxt').textContent='+$'+dtp;
}
function renderSession(){const m=S.simMin;
 $('#clock').textContent=effLive()?new Date().toLocaleTimeString('en-US',{timeZone:'America/New_York',hour12:false})+' EST':fmtTime(m)+' EST';
 $('#timeOut').textContent=fmtTime(m);
 const p=$('#sessionPill');
 if(m<570){p.textContent='PRE-OPEN';p.className='pill lock'}
 else if(m<600){p.textContent='OPEN VOL · NO TRADES';p.className='pill lock'}
 else if(m<605){p.textContent='DATA WINDOW';p.className='pill data'}
 else if(m<960){p.textContent='LIVE · RULES ON';p.className='pill live'}
 else{p.textContent='CLOSED';p.className='pill'}
}
function ping(f){if(!S.sound)return;try{audio=audio||new (window.AudioContext||window.webkitAudioContext)();
 const o=audio.createOscillator(),g=audio.createGain();o.type='sine';o.frequency.value=f;
 g.gain.setValueAtTime(.0001,audio.currentTime);g.gain.exponentialRampToValueAtTime(.08,audio.currentTime+.02);
 g.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.25);
 o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+.3)}catch(e){}}
function toast(msg,undo){const t=document.createElement('div');t.className='toast';t.innerHTML='<span>'+esc(msg)+'</span>';
 if(undo){const b=document.createElement('button');b.textContent='UNDO';b.onclick=function(){undo();t.remove()};t.appendChild(b)}
 $('#toasts').appendChild(t);setTimeout(function(){t.remove()},4200)}
function download(name,url){try{const a=document.createElement('a');a.download=name;a.href=url;a.rel='noopener';
 document.body.appendChild(a);a.click();a.remove();}catch(e){try{window.open(url,'_blank')}catch(e2){}}}
function update(regen){if(regen)cache={};renderVerdict();renderTiles();renderGex();drawMain();renderNews();renderCal();renderTech();renderInter();renderRisk();renderSession();renderFeedLines();$('#tfLabel').textContent=S.tf==='D'?'Daily':S.tf;persist()}

const scenWrap=$('#scenBtns');
Object.keys(SC).forEach(k=>{const b=document.createElement('button');b.textContent=SC[k].label;b.dataset.k=k;
 b.onclick=function(){S.scenario=k;lastLivePrice=null;syncScen();update(true);ping(520)};scenWrap.appendChild(b)});
function syncScen(){$$('#scenBtns button').forEach(b=>b.classList.toggle('on',b.dataset.k===S.scenario))}
$('#modeSel').onchange=e=>{S.mode=e.target.value;renderVerdict();persist()};
$('#spikeR').oninput=e=>{S.spike=+e.target.value;$('#spikeOut').textContent=S.spike+'%';renderVerdict();persist()};
$('#extR').oninput=e=>{S.extreme=+e.target.value;$('#extOut').textContent=S.extreme;renderVerdict();persist()};
$('#meanRevT').onchange=e=>{S.meanRev=e.target.checked;renderVerdict();renderInter();persist()};
$('#guardT').onchange=e=>{S.guard=e.target.checked;renderVerdict();persist()};
$('#feedT').onchange=e=>{S.useFeed=e.target.checked;FEED.ok=!!(S.useFeed&&FEED.c5.length>10);cache={};update(false);ping(600)};
$('#tfSel').onchange=e=>{S.tf=e.target.value;lastLivePrice=null;update(true)};
$('#timeR').oninput=e=>{S.simMin=+e.target.value;renderSession();renderVerdict();drawMain();persist()};
$('#styleT').onchange=e=>{S.candles=e.target.checked;drawMain();persist()};
$('#ma20T').onchange=e=>{S.ma20=e.target.checked;drawMain();persist()};
$('#ma200T').onchange=e=>{S.ma200=e.target.checked;drawMain();persist()};
$('#vwapT').onchange=e=>{S.vwap=e.target.checked;drawMain();persist()};
$('#guidesT').onchange=e=>{S.guides=e.target.checked;drawMain();persist()};
$('#liveT').onchange=e=>{S.live=e.target.checked;drawMain();persist()};
$('#pauseBtn').onclick=()=>{S.live=!S.live;$('#liveT').checked=S.live;drawMain();persist();ping(S.live?660:330)};
$('#spdR').oninput=e=>{S.speed=+e.target.value;$('#spdOut').textContent=S.speed.toFixed(1)+'×';persist()};
$('#tvolR').oninput=e=>{S.tvol=+e.target.value;$('#tvolOut').textContent=S.tvol.toFixed(1)+'×';persist()};
$('#sealBtn').onclick=()=>{sealBar(getLive());cache={};drawMain();ping(760)};
$('#resetLiveBtn').onclick=()=>{const k=liveKey();const snap=liveStore[k]?JSON.parse(JSON.stringify(liveStore[k])):null;
 delete liveStore[k];cache={};drawMain();toast('Sim tape reset',function(){if(snap)liveStore[k]=snap;cache={};drawMain()})};
$('#stopDn').onclick=()=>{S.stop=clamp(S.stop-5,5,100);renderRisk();renderVerdict();persist()};
$('#stopUp').onclick=()=>{S.stop=clamp(S.stop+5,5,100);renderRisk();renderVerdict();persist()};
$('#stopIn').onchange=e=>{S.stop=clamp(+e.target.value||25,5,100);renderRisk();renderVerdict();persist()};
$('#ctDn').onclick=()=>{S.ct=clamp(S.ct-1,1,5);renderRisk();renderVerdict();persist()};
$('#ctUp').onclick=()=>{S.ct=clamp(S.ct+1,1,5);renderRisk();renderVerdict();persist()};
$('#ctIn').onchange=e=>{S.ct=clamp(+e.target.value||1,1,5);renderRisk();renderVerdict();persist()};
$('#pnlDn').onclick=()=>{S.pnl-=25;renderRisk();renderVerdict();persist()};
$('#pnlUp').onclick=()=>{S.pnl+=25;renderRisk();renderVerdict();persist()};
$('#pnlIn').onchange=e=>{S.pnl=+e.target.value||0;renderRisk();renderVerdict();persist()};
$('#b0').onclick=()=>{S.bullets[0]=!S.bullets[0];renderRisk();renderVerdict();persist();ping(440)};
$('#b1').onclick=()=>{S.bullets[1]=!S.bullets[1];renderRisk();renderVerdict();persist();ping(440)};
$('#soundBtn').onclick=()=>{S.sound=!S.sound;$('#soundBtn').textContent=S.sound?'🔊':'🔇';
 if(!S.sound){try{speechSynthesis.cancel()}catch(e){}COP.queue=[]}
 persist();copilotPill();if(S.sound)ping(660)};
$('#resetBtn').onclick=()=>{undoSnap=JSON.parse(JSON.stringify(S));const savedSnap=JSON.parse(JSON.stringify(saved));
 S=Object.assign({},DEF,{bullets:[false,false]});saved={};syncInputs();syncScen();update(true);
 toast('Reset to defaults',function(){S=undoSnap;saved=savedSnap;syncInputs();syncScen();update(true)})};
$('#randBtn').onclick=()=>{const ks=Object.keys(SC);S.scenario=ks[Math.floor(Math.random()*ks.length)];
 S.spike=+(2+Math.random()*8).toFixed(1);S.extreme=Math.round(24+Math.random()*12);
 syncInputs();syncScen();update(true);ping(600);toast('Shuffled: '+SC[S.scenario].label)};
$('#pngBtn').onclick=()=>{download('NQ_'+(effLive()?FEED.contract:'sim')+'_'+S.tf+'.png',$('#nqChart').toDataURL('image/png'));toast('Chart PNG exported')};
$('#jsonBtn').onclick=()=>{const v=verdict();const blob=new Blob([JSON.stringify({settings:S,verdict:{title:v.title,short:v.shortP,long:v.longP},feed:{ok:effLive(),contract:FEED.contract,ts:FEED.ts},wire:{ok:wireLive(),items:FEED.news.length,ts:FEED.newsTs},cal:{ok:!!FEED.cal,events:FEED.cal?FEED.cal.events.length:0,ai:!!FEED.calai},gex:{ok:!!FEED.gex,regime:FEED.gex?FEED.gex.regime:null},copilot:{armed:COP.armed,voice:S.voice,log:COP.log.slice(0,10)},savedHeadlines:Object.keys(saved).filter(k=>saved[k])},null,2)],{type:'application/json'});
 download('nq_snapshot.json',URL.createObjectURL(blob));toast('Snapshot JSON exported')};
$$('.tab').forEach(t=>t.onclick=()=>{$$('.tab').forEach(x=>x.classList.toggle('on',x===t));
 ['macro','news','tech','inter'].forEach(k=>$('#tab-'+k).hidden=k!==t.dataset.tab);
 if(t.dataset.tab==='macro')requestAnimationFrame(drawMain);
 if(t.dataset.tab==='news')renderCal();
 if(t.dataset.tab==='inter')renderInter();
 if(t.dataset.tab==='tech')renderTech()});
$$('.chip[data-f]').forEach(c=>c.onclick=()=>{newsF=c.dataset.f;$$('.chip[data-f]').forEach(x=>x.classList.toggle('on',x===c));renderNews()});
$('#newsSearch').oninput=e=>{newsQ=e.target.value.toLowerCase();renderNews()};
$$('.chip[data-tf]').forEach(c=>c.onclick=()=>{techF=c.dataset.tf;$$('.chip[data-tf]').forEach(x=>x.classList.toggle('on',x===c));renderTech()});
$('#techSearch').oninput=e=>{techQ=e.target.value.toLowerCase();renderTech()};
$('#techSort').onchange=e=>{techSort=e.target.value;renderTech()};
$('#techSrc').onchange=e=>{techSrc=e.target.value;renderTech()};
$('#clearSaved').onclick=()=>{const snap=JSON.parse(JSON.stringify(saved));const had=Object.keys(snap).some(k=>snap[k]);
 saved={};renderTech();persist();
 if(had)toast('Saved headlines cleared',function(){saved=snap;renderTech();persist()});else toast('Nothing saved yet')};
$('#techWatch').addEventListener('click',e=>{const w=e.target.closest('[data-wtk]');if(!w)return;
 techTk=techTk===w.dataset.wtk?null:w.dataset.wtk;renderTech();ping(700)});
$('#techList').addEventListener('click',e=>{
 const st=e.target.closest('[data-star]');
 if(st){const id=st.dataset.star;saved[id]=!saved[id];renderTech();persist();ping(saved[id]?880:440);return}
 const tk=e.target.closest('[data-tk]');
 if(tk){techTk=techTk===tk.dataset.tk?null:tk.dataset.tk;renderTech();ping(700);return}
 const hl=e.target.closest('[data-link]');
 if(hl&&hl.dataset.link){window.open(hl.dataset.link,'_blank','noopener');ping(760)}});
const wrap=$('#chartWrap');
wrap.addEventListener('pointermove',e=>{const r=wrap.getBoundingClientRect();mouse={x:e.clientX-r.left,y:e.clientY-r.top};drawMain()});
wrap.addEventListener('pointerleave',()=>{mouse=null;drawMain()});

/* co-pilot controls */
$('#voiceT').onchange=e=>{S.voice=e.target.checked;if(!S.voice){try{speechSynthesis.cancel()}catch(e2){}COP.queue=[]}copilotPill();persist()};
$('#voiceSel').onchange=e=>{S.vName=e.target.value;persist()};
$('#vRateR').oninput=e=>{S.vRate=+e.target.value;$('#vRateOut').textContent=S.vRate.toFixed(2)+'×';persist()};
$('#vVolR').oninput=e=>{S.vVol=+e.target.value;$('#vVolOut').textContent=Math.round(S.vVol*100)+'%';persist()};
$('#vPitchR').oninput=e=>{S.vPitch=+e.target.value;$('#vPitchOut').textContent=S.vPitch.toFixed(1);persist()};
$('#vVerbSel').onchange=e=>{S.vVerb=e.target.value;persist()};
$('#vCoolR').oninput=e=>{S.vCool=+e.target.value;$('#vCoolOut').textContent=S.vCool+'s';persist()};
$('#vReadT').onchange=e=>{S.vReadAI=e.target.checked;persist()};
$('#armBtn').onclick=()=>{armVoice();say('Co-pilot online. NQ command ready.',3)};
$('#testBtn').onclick=()=>{armVoice();say('Voice check. Rate '+S.vRate.toFixed(1)+'. Volume '+Math.round(S.vVol*100)+' percent.',3)};
$('#deskBtn').onclick=()=>{armVoice();deskRead()};
$('#askBtn').onclick=()=>{armVoice();askDash()};
$('#copClear').onclick=()=>{COP.log=[];renderCopLog()};
window.addEventListener('pointerdown',function(){armVoice()},{once:true});
window.addEventListener('beforeunload',function(){try{speechSynthesis.cancel()}catch(e){}});
if(vSupported()){speechSynthesis.onvoiceschanged=fillVoices;fillVoices()}

new ResizeObserver(()=>{drawMain();renderTiles()}).observe(wrap);

function intake(p){onFeed(p)}
try{if(window.parent&&window.parent.__NQ_PAYLOAD)intake(window.parent.__NQ_PAYLOAD)}catch(e){}
try{window.parent.addEventListener('nqfeed',e=>intake(e.detail))}catch(e){}
window.addEventListener('message',e=>{if(e.data&&e.data.type==='nqfeed')intake(e.data.payload)});

let lastT=performance.now(),wireTick=0;
setInterval(()=>{const now=performance.now();let dt=clamp((now-lastT)/1000,0,.5);lastT=now;
 if(!effLive()&&S.live){doTick(dt*S.speed);
  const L=getLive();const price=L.f.c;
  if(lastLivePrice!==null&&price!==lastLivePrice)tickFlash=price>lastLivePrice?1:-1;
  lastLivePrice=price;cache={};drawMain();
  const t=engine().tier+(S.mode==='legacy'?9:0);if(t!==lastTier)renderVerdict();}
 if(effLive()){const rem=Math.max(0,FEED.poll-(Date.now()/1000-FEED.ts));
  $('#barCd').innerHTML='next poll <b>'+Math.ceil(rem)+'s</b>';}
 else{const L=liveStore[liveKey()];$('#barCd').innerHTML='sim bar <b>'+Math.max(0,barSec()-L.el).toFixed(0)+'s</b>';}
 renderFeedLines();pumpSpeech();copilotPill();
 wireTick++;if(wireTick%30===0&&!$('#tab-tech').hidden)renderTech();
 if(wireTick%15===0){renderCal();renderVerdict();if(!$('#tab-inter').hidden)renderInter();}
},1000);
syncInputs();syncScen();update(true);renderCopLog();copilotPill();
})();
</script>
</body>
</html>
"""


def _pump(payload):
    js = json.dumps(payload)
    components.html(
        "<script>try{window.parent.__NQ_PAYLOAD=" + js + ";"
        "window.parent.dispatchEvent(new CustomEvent('nqfeed',{detail:" + js + "}));"
        "window.parent.postMessage({type:'nqfeed',payload:" + js + "},'*');}catch(e){}</script>",
        height=0,
    )


def _pump_full():
    p = dict(build_payload(contract, int(poll)))
    p["calai"] = calendar_ai(p.get("cal") or {}, p)
    _pump(p)


if hasattr(st, "fragment"):
    @st.fragment(run_every=int(poll))
    def _feed_fragment():
        _pump_full()
    _feed_fragment()
else:
    _pump_full()

components.html(HTML, height=2100, scrolling=True)


def _bare_fallback() -> None:
    try:
        from streamlit.runtime.scriptrunner import get_script_run_ctx
        if get_script_run_ctx() is not None:
            return
    except Exception:
        return
    import pathlib
    import webbrowser

    out = pathlib.Path(__file__).with_name("index.html")
    out.write_text(HTML, encoding="utf-8")
    try:
        webbrowser.open(out.as_uri())
    except Exception:
        pass
    print("NQ COMMAND dashboard written to:", out)


if __name__ == "__main__":
    _bare_fallback()
    render_gamma_panel()
