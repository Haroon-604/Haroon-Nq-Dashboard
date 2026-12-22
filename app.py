# -*- coding: utf-8 -*-
"""
NQ COMMAND · Haroon — v2.4 "Live Tape"
Streamlit entry point: app.py

Adds a real streaming engine to the NQ/MNQ chart: a forming candle ticks
live (OHLC + volume), bars seal on a per-timeframe clock, the last-price
line/tag flashes per tick, macro tiles + VXN gauge drift with the tape,
and the fear engine re-tiers when live VXN crosses a threshold.
Controls: live toggle, tick speed, tape volatility, force-seal, step,
reset-live (with undo), VWAP overlay. All prior features carried forward.
"""

import streamlit as st
import streamlit.components.v1 as components

st.set_page_config(
    page_title="NQ COMMAND · Haroon",
    page_icon="📊",
    layout="wide",
    initial_sidebar_state="collapsed",
)

st.markdown(
    """
    <style>
      #MainMenu, footer, header {visibility: hidden; height: 0 !important;}
      [data-testid="stAppViewContainer"], [data-testid="stHeader"] {background: #05070d;}
      .block-container {padding: 0 !important; max-width: 100% !important;}
      iframe {display: block; width: 100%; border: none;}
      [data-testid="stAppViewContainer"] ::-webkit-scrollbar {width: 10px;}
      [data-testid="stAppViewContainer"] ::-webkit-scrollbar-track {background: #0a0f1c;}
      [data-testid="stAppViewContainer"] ::-webkit-scrollbar-thumb {
        background: linear-gradient(180deg, #27395c, #3a2a55); border-radius: 6px;}
    </style>
    """,
    unsafe_allow_html=True,
)

HTML = r"""<!DOCTYPE html>
<html lang="en">
<head>
<meta charset="UTF-8">
<meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>NQ COMMAND · Haroon — Live Tape</title>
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
  background-image:url("data:image/svg+xml,%3Csvg xmlns='http://www.w3.org/2000/svg' width='140' height='140'%3E%3Cfilter id='n'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='2'/%3E%3C/filter%3E%3Crect width='140' height='140' filter='url(%23n)' opacity='0.6'/%3E%3C/svg%3E")}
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
.btn:focus-visible,input:focus-visible,select:focus-visible{outline:2px solid var(--cyan);outline-offset:2px}
.wrap{max-width:1560px;margin:0 auto;padding:86px 20px 40px}
.verdict{border-radius:16px;padding:20px 24px;margin-bottom:18px;border:1px solid;position:relative;overflow:hidden;
  animation:rise .6s cubic-bezier(.2,.8,.2,1) both}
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
.card{background:linear-gradient(180deg,var(--panel),var(--panel2));border:1px solid var(--line);border-radius:16px;padding:16px;
  animation:rise .6s cubic-bezier(.2,.8,.2,1) both}
.card h3{font-size:13px;letter-spacing:2px;color:var(--mut);font-weight:600;text-transform:uppercase;display:flex;align-items:center;gap:8px;margin-bottom:12px}
.card h3 .dot{width:7px;height:7px;border-radius:50%;background:var(--cyan);box-shadow:0 0 8px var(--cyan)}
@keyframes rise{from{opacity:0;transform:translateY(14px)}to{opacity:1;transform:none}}
.d1{animation-delay:.05s}.d2{animation-delay:.12s}.d3{animation-delay:.2s}.d4{animation-delay:.28s}.d5{animation-delay:.36s}
.tabs{display:flex;gap:6px;margin-bottom:14px;flex-wrap:wrap}
.tab{font-family:var(--disp);font-weight:600;font-size:13.5px;color:var(--mut);background:transparent;border:1px solid transparent;
  border-radius:10px;padding:8px 16px;cursor:pointer;transition:all .18s}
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
.tip{position:absolute;pointer-events:none;background:rgba(8,12,22,.94);border:1px solid var(--line2);border-radius:8px;
  padding:8px 10px;font-family:var(--mono);font-size:11px;color:var(--ink);display:none;z-index:5;white-space:nowrap;box-shadow:0 6px 20px rgba(0,0,0,.5)}
.livebadge{font-family:var(--mono);font-size:10px;padding:3px 9px;border-radius:6px;border:1px solid var(--bull);color:var(--bull);
  display:inline-flex;align-items:center;gap:6px;margin-left:10px}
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
select,input[type=number]{font-family:var(--mono);font-size:13px;color:var(--ink);background:var(--bg1);border:1px solid var(--line2);
  border-radius:8px;padding:8px 10px;width:100%}
input[type=range]{-webkit-appearance:none;appearance:none;width:100%;height:6px;border-radius:4px;
  background:linear-gradient(90deg,var(--bull),var(--amber) 45%,var(--bear) 70%,var(--mag));outline:none;cursor:pointer}
input[type=range]::-webkit-slider-thumb{-webkit-appearance:none;width:18px;height:18px;border-radius:50%;background:var(--ink);
  border:3px solid var(--cyan);box-shadow:0 0 10px rgba(57,198,255,.6);cursor:grab}
input[type=range]::-moz-range-thumb{width:16px;height:16px;border-radius:50%;background:var(--ink);border:3px solid var(--cyan);cursor:grab}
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
.scen button{font-family:var(--mono);font-size:11px;padding:8px 6px;border-radius:8px;border:1px solid var(--line2);
  background:var(--bg1);color:var(--mut);cursor:pointer;transition:all .15s}
.scen button:hover{color:var(--ink);border-color:var(--cyan)}
.scen button.on{color:var(--ink);border-color:var(--mag);background:rgba(228,85,247,.12);box-shadow:0 0 12px rgba(228,85,247,.2)}
.step{display:flex;gap:6px;align-items:center}
.step button{width:32px;height:32px;flex:none;border-radius:8px;border:1px solid var(--line2);background:var(--bg1);color:var(--cyan);
  font-size:16px;cursor:pointer;transition:all .15s}
.step button:hover{border-color:var(--cyan);box-shadow:0 0 10px rgba(57,198,255,.3)}
.step input{text-align:center}
.row{display:flex;gap:8px;flex-wrap:wrap}
.row .btn{flex:1;justify-content:center;font-size:12px;padding:8px 8px}
.bullets{display:flex;gap:8px;margin:8px 0}
.bullet{flex:1;font-family:var(--mono);font-size:12px;padding:9px;border-radius:8px;border:1px solid var(--bull);
  background:rgba(61,220,132,.08);color:var(--bull);cursor:pointer;text-align:center;transition:all .2s}
.bullet.used{border-color:var(--line2);background:var(--bg1);color:var(--dim);text-decoration:line-through}
.meter{height:10px;border-radius:6px;background:var(--bg1);border:1px solid var(--line);overflow:hidden;margin:4px 0 10px}
.meter i{display:block;height:100%;width:0;transition:width .4s}
.meter.dll i{background:linear-gradient(90deg,var(--amber),var(--bear))}
.meter.dtp i{background:linear-gradient(90deg,var(--bull),var(--lime))}
.mlabel{font-family:var(--mono);font-size:11px;color:var(--mut);display:flex;justify-content:space-between}
.newsctl{display:flex;gap:8px;flex-wrap:wrap;margin-bottom:12px;align-items:center}
.chip{font-family:var(--mono);font-size:11px;padding:6px 12px;border-radius:999px;border:1px solid var(--line2);background:var(--bg1);
  color:var(--mut);cursor:pointer;transition:all .15s}
.chip.on{color:var(--ink);border-color:var(--cyan);background:rgba(57,198,255,.1)}
.newsctl input[type=text]{font-family:var(--mono);font-size:12px;background:var(--bg1);border:1px solid var(--line2);border-radius:8px;
  padding:7px 12px;color:var(--ink);flex:1;min-width:160px}
.newsctl select{width:auto;min-width:130px}
.newslist{display:flex;flex-direction:column;gap:8px;max-height:520px;overflow-y:auto;padding-right:6px}
.news{display:grid;grid-template-columns:64px 1fr auto;gap:12px;align-items:center;background:var(--panel);border:1px solid var(--line);
  border-radius:10px;padding:11px 14px;animation:rise .4s both}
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
.regime{margin-top:14px;padding:14px 16px;border-radius:12px;border:1px solid rgba(57,198,255,.3);
  background:linear-gradient(120deg,rgba(57,198,255,.08),rgba(228,85,247,.08));font-size:14px}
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
.tcard .th{display:flex;align-items:flex-start;gap:10px}
.tcard .tt{font-family:var(--mono);font-size:11px;color:var(--cyan);padding-top:2px;flex:none}
.tcard .hl{font-size:14.5px;font-weight:600;flex:1}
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
.why{display:grid;grid-template-columns:1fr 1fr;gap:14px;margin-top:18px}
.why pre{font-family:var(--mono);font-size:12px;background:var(--bg1);border:1px solid var(--line);border-radius:10px;
  padding:14px;overflow-x:auto;color:var(--mut);line-height:1.7}
.why pre .bad{color:var(--bear)}.why pre .good{color:var(--bull)}.why pre .hl{color:var(--cyan)}
.why h4{font-size:13px;letter-spacing:1px;margin-bottom:8px}
.why ul{margin:10px 0 0 18px;color:var(--mut);font-size:13.5px;display:grid;gap:6px}
.why ul b{color:var(--ink)}
.toasts{position:fixed;bottom:20px;right:20px;z-index:100;display:flex;flex-direction:column;gap:8px}
.toast{background:rgba(10,15,28,.95);border:1px solid var(--cyan);border-radius:10px;padding:11px 16px;font-size:13px;
  box-shadow:0 8px 30px rgba(0,0,0,.5);display:flex;gap:12px;align-items:center;animation:rise .3s both}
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
    NQ&nbsp;COMMAND <small>/ HAROON · v2.4 LIVE-TAPE</small>
  </div>
  <span class="pill" id="sessionPill">—</span>
  <span class="clock" id="clock">10:20:00 EST</span>
  <span class="pill live" id="livePill"><i style="display:inline-block;width:6px;height:6px;border-radius:50%;background:currentColor;margin-right:6px;animation:blink 1s infinite"></i>LIVE</span>
  <span class="pill" id="autoPill">auto 15:00</span>
  <div class="spacer"></div>
  <button class="btn icon" id="pauseBtn" title="Pause / resume the live tape">⏸</button>
  <button class="btn icon" id="soundBtn" title="Mute all sounds">🔊</button>
  <button class="btn primary" id="refreshBtn">⟳ Refresh now</button>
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
          <h3><span class="dot"></span> NQ / MNQ · <span id="tfLabel">5m</span>
            <span class="livebadge" id="liveBadge"><i></i>LIVE</span>
            <span class="cd" id="barCd">next bar <b>—</b></span>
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
            <span><i style="background:#39c6ff"></i>Gap floor / open</span>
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
<span class="bad">// 24.3 = ELEVATED, not extreme.</span>
<span class="bad">// It blocked the side the trend was on.</span></pre>
            <ul>
              <li><b>VXN measures expected swing, not direction.</b> It spikes on crashes <i>and</i> on violent short-squeezes.</li>
              <li><b>Rising fear below extreme = momentum confirmation.</b> The trend is down; fear rising with it supports shorts on retests.</li>
              <li><b>"Don't short" belongs at capitulation</b> (VXN ≥ 30 / Δ ≥ 12%) — that's where late shorts get squeezed, not at +7%.</li>
            </ul>
          </div>
          <div class="card d4">
            <h4 style="color:var(--bull)">✓ THE FIXED TIER ENGINE</h4>
            <pre><span class="good">// level + rate + context + your rulebook</span>
tier = <span class="hl">0</span> calm      <span class="good">// VXN&lt;18, |Δ| small</span>
tier = <span class="hl">1</span> building  <span class="good">// fear rising w/ trend</span>
tier = <span class="hl">2</span> spike     <span class="good">// Δ≥thresh OR VXN≥ext−4</span>
tier = <span class="hl">3</span> capitulation <span class="good">// VXN≥ext OR Δ≥2.4×thresh</span>
<span class="hl">if</span> (yields↓ &amp;&amp; DXY↓) squeezeRisk++;
<span class="hl">if</span> (nearSessionLow) extensionFilter = on;
<span class="hl">if</span> (meanRevWeeks) prefer flush-&amp;-reclaim;</pre>
            <ul>
              <li><b>Tier 2 (today):</b> shorts valid on <b>retests of 27,800 / 27,777</b> only — 1 MNQ, 25-pt stops, no market orders at the lows.</li>
              <li><b>Tier 3:</b> the old "do not short" message — now correctly reserved for true capitulation.</li>
              <li><b>Overrides:</b> pre-10:00 lock, $500 DLL / $750 DTP hard stops, 2-bullet cap.</li>
            </ul>
          </div>
        </div>
      </section>

      <section id="tab-news" hidden>
        <div class="card d1">
          <h3><span class="dot"></span> Session Feed · Dec 22 2026</h3>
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
            <span style="margin-left:auto;font-family:var(--mono);font-size:11px" id="techDrag"></span></h3>
          <div class="watch" id="techWatch"></div>
          <div class="sentwrap">
            <div class="sentbar" id="sentBar"></div>
            <div class="sentlbl"><span id="sentBull"></span><span id="sentNeut"></span><span id="sentBear"></span></div>
          </div>
          <div class="newsctl">
            <button class="chip on" data-tf="all">All</button>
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
          <h3><span class="dot" style="background:var(--gold);box-shadow:0 0 8px var(--gold)"></span> NDX Weight → NQ Point Contribution (today)</h3>
          <div class="wtable" id="techWeights"></div>
          <div class="regime" id="techNote"></div>
        </div>
      </section>

      <section id="tab-inter" hidden>
        <div class="card d1">
          <h3><span class="dot"></span> Cross-Asset Correlation to NQ</h3>
          <div class="imgrid" id="imGrid"></div>
          <div class="regime" id="regime"></div>
        </div>
      </section>
    </main>

    <aside class="rail">
      <div class="card d1">
        <h3><span class="dot" style="background:var(--bull);box-shadow:0 0 8px var(--bull)"></span> Live Tape</h3>
        <div class="toggle"><span>Stream NQ / MNQ</span><label class="sw"><input type="checkbox" id="liveT" checked><i></i></label></div>
        <div class="ctl"><label>Tick speed <output id="spdOut">1.0×</output></label>
          <input type="range" id="spdR" min="0.5" max="4" step="0.5" value="1"></div>
        <div class="ctl"><label>Tape volatility <output id="tvolOut">1.0×</output></label>
          <input type="range" id="tvolR" min="0.3" max="3" step="0.1" value="1"></div>
        <div class="mlabel"><span>Bar seals in</span><span id="sealIn">—</span></div>
        <div class="meter dtp"><i id="sealBar"></i></div>
        <div class="mlabel"><span>Bars sealed this session</span><span id="sealCt">0</span></div>
        <div class="row" style="margin-top:8px">
          <button class="btn" id="sealBtn">⏭ Seal bar</button>
          <button class="btn" id="stepBtn">＋1 tick</button>
        </div>
        <div class="row" style="margin-top:8px">
          <button class="btn" id="resetLiveBtn">↺ Reset live</button>
        </div>
      </div>

      <div class="card d1">
        <h3><span class="dot" style="background:var(--mag);box-shadow:0 0 8px var(--mag)"></span> Market Scenario</h3>
        <div class="scen" id="scenBtns"></div>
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
        <div class="ctl"><label>Sim clock (EST) <output id="timeOut">10:20</output></label>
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

      <div class="card d5">
        <h3><span class="dot" style="background:var(--cyan)"></span> Actions</h3>
        <div class="row">
          <button class="btn" id="resetBtn">↺ Reset</button>
          <button class="btn" id="randBtn">🎲 Shuffle</button>
        </div>
        <div class="row" style="margin-top:8px">
          <button class="btn" id="pngBtn">⬇ PNG</button>
          <button class="btn" id="jsonBtn">⬇ JSON</button>
        </div>
      </div>
    </aside>
  </div>
  <footer>SIMULATED FEED · DEC 22 2026 · BUILT FOR HAROON'S RULEBOOK — 2 TRADES / $500 DLL / $750 DTP / 10:00 EST / 1 MNQ &gt;25pt · NOT FINANCIAL ADVICE</footer>
</div>
<div class="toasts" id="toasts"></div>

<script>
'use strict';
(function(){
const $=s=>document.querySelector(s), $$=s=>Array.from(document.querySelectorAll(s));
const clamp=(v,a,b)=>Math.max(a,Math.min(b,v));
const fmt=(n,d)=>n.toLocaleString('en-US',{minimumFractionDigits:d,maximumFractionDigits:d});

const DEF={scenario:'today',tf:'5m',mode:'fixed',spike:5,extreme:30,simMin:620,guard:true,meanRev:true,
  candles:true,ma20:true,ma200:true,vwap:true,guides:true,stop:25,ct:1,pnl:0,bullets:[false,false],sound:true,
  live:true,speed:1,tvol:1};
let S=Object.assign({},DEF,{bullets:[false,false]});
let seedSalt=0, autoLeft=900, lastTier=null, audio=null, undoSnap=null;
let saved={}, techF='all', techQ='', techTk=null, techSort='new', techSrc='all', lastTechSc=null;
let liveStore={}, macro=null, lastLivePrice=null, tickFlash=0;

const NDXW={NVDA:8.4,AAPL:8.8,MSFT:7.9,AMZN:5.2,GOOGL:5.0,META:4.6,TSLA:3.1,AVGO:3.4};

const SC={
 today:{label:'DEC 22 · DATA MISS',vxn:24.32,vxnD:7.14,dxy:106.01,dxyD:-0.15,y10:5.01,y10D:-0.01,
  nq:27862,gap:[27800,28180],low:27710,supply:28040,vol5:26,
  k5:[[0,28050],[.15,28180],[.3,28160],[.42,27980],[.5,27800],[.58,27710],[.66,27873],[.74,27840],[.82,27745],[.9,27790],[1,27862]],
  kD:[[0,26200],[.5,27400],[.8,28300],[.93,28180],[1,27862]],volD:170,
  regime:'<b>GROWTH SCARE, WATCH THE SQUEEZE.</b> Confidence 92.2 vs 103.3 = consumers rolling over. VXN +7.1% confirms downside momentum, but 10Y flat-to-down + DXY −0.15 keeps the "bad-news = Fed-cut" squeeze alive. Short retests, never the hole.',
  corr:{ES:.94,VXN:-.86,DXY:-.31,'10Y':-.12,GC:.18,CL:-.22,BTC:.41},
  im:{ES:6912.5,ESd:-.62,GC:2748.2,GCd:.31,CL:71.84,CLd:-.88,BTC:97420,BTCd:-1.4},
  watch:{NVDA:[146.2,-2.3],AAPL:[244.8,.4],MSFT:[452.1,.2],AMZN:[228.4,-.9],GOOGL:[196.3,-.5],META:[612.7,-1.2],TSLA:[412.5,-3.1],AVGO:[232.6,-1.6]},
  tech:[
   {t:'09:12',src:'REUTERS TECH',imp:'high',sent:'bear',tk:['NVDA','AVGO'],pts:-32,hl:'NVDA slips 2.3% premarket as export-curbs chatter resurfaces around AI accelerators.',sum:'Semis lead the gap-down; AVGO sympathizes −1.6%. Watch for a retest, not a chase.'},
   {t:'08:47',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['TSLA'],pts:-26,hl:'TSLA −3.1% after delivery-cut worries hit the tape ahead of the confidence miss.',sum:'High-beta name amplifying the risk-off move; adds drag to NQ beyond its index weight.'},
   {t:'08:15',src:'CNBC TECH',imp:'med',sent:'bull',tk:['AAPL'],pts:10,hl:'AAPL holds green on services-strength checks; defenders step in at the 244 shelf.',sum:'The cushion in the mega-cap tape — one reason the gap has not gone full gap-and-go.'},
   {t:'07:58',src:'THE VERGE',imp:'med',sent:'neut',tk:['MSFT'],pts:4,hl:'MSFT cloud guidance intact; Azure checks steady into the print.',sum:'Neutral-to-firm. Not a driver today, but keeps the bid under the index on rebounds.'},
   {t:'07:31',src:'WIRED',imp:'med',sent:'bear',tk:['META'],pts:-14,hl:'META ad-channel checks soft; agencies report Q1 pacing below plan.',sum:'−1.2% premarket. Consumer-confidence miss and ad softness rhyme — growth scare fuel.'},
   {t:'06:50',src:'REUTERS TECH',imp:'low',sent:'neut',tk:['GOOGL'],pts:-6,hl:'GOOGL antitrust headline risk simmering; no new ruling today.',sum:'Background noise, −0.5%. Not a trade trigger on its own.'},
   {t:'06:12',src:'BLOOMBERG TECH',imp:'med',sent:'bear',tk:['AMZN'],pts:-12,hl:'AMZN logistics-cost note circulates; margins questioned into 2027.',sum:'−0.9%. Adds to the consumer-weakness narrative from the confidence data.'},
   {t:'05:40',src:'CNBC TECH',imp:'low',sent:'bull',tk:['AVGO'],pts:5,hl:'AVGO AI custom-silicon orders intact per supply-chain checks.',sum:'Offsets part of the semi drag; watch it as the first name to reclaim on a squeeze.'}],
  news:[
   {t:'10:00',tag:'DATA',imp:'high',txt:'CB Consumer Confidence 92.2 vs 103.3 est — 11-pt miss, biggest of the year.',sub:'prior 101.6 · growth scare headline'},
   {t:'10:00',tag:'VOL',imp:'high',txt:'VXN +7.14% to 24.32 — elevated fear, NOT capitulation (extreme = 30+).',sub:'tier-2: short retests only, 1 MNQ'},
   {t:'10:00',tag:'DATA',imp:'low',txt:'Richmond Manufacturing 4 vs 3 est — in line with prior. Non-event.',sub:'ignore'},
   {t:'09:30',tag:'VOL',imp:'med',txt:'NQ opens inside gap, flushes 27,710 then reclaims 27,800.',sub:'gap-and-go vs fill still undecided'},
   {t:'09:12',tag:'TECH',imp:'high',txt:'NVDA −2.3% premarket on export-curbs chatter; semis lead the gap-down.',sub:'see Tech News -2 for the full desk'},
   {t:'08:47',tag:'TECH',imp:'high',txt:'TSLA −3.1% on delivery-cut worries — high-beta drag on NQ.',sub:'see Tech News -2'},
   {t:'08:30',tag:'RATES',imp:'med',txt:'10Y holds 5.01%, DXY −0.15 to 106.01 — no dollar bid into the miss.',sub:'squeeze risk stays on the table'},
   {t:'08:15',tag:'TECH',imp:'med',txt:'AAPL green on services strength — the mega-cap cushion today.',sub:'see Tech News -2'},
   {t:'04:00',tag:'VOL',imp:'high',txt:'Overnight: NQ gaps −380 pts (28,180 → 27,800) on confidence jitters.',sub:'gap zone now overhead resistance'}]},
 calm:{label:'CALM DRIFT',vxn:15.2,vxnD:.8,dxy:105.4,dxyD:.1,y10:4.98,y10D:.02,
  nq:28410,gap:[28300,28420],low:28280,supply:28520,vol5:14,
  k5:[[0,28300],[.3,28330],[.55,28280],[.75,28370],[1,28410]],kD:[[0,26800],[.6,27800],[1,28410]],volD:120,
  regime:'<b>RISK-ON GRIND.</b> VXN 15 = complacent tape. Trend playbook live both ways; pullbacks to the 20 MA are the A+ entries. No fear override.',
  corr:{ES:.96,VXN:-.78,DXY:-.22,'10Y':.1,GC:.05,CL:.15,BTC:.5},
  im:{ES:7048,ESd:.3,GC:2731,GCd:-.1,CL:72.6,CLd:.4,BTC:99800,BTCd:1.1},
  watch:{NVDA:[149.8,.6],AAPL:[246.2,.5],MSFT:[455.0,.4],AMZN:[230.9,.3],GOOGL:[198.1,.4],META:[620.4,.6],TSLA:[428.0,.8],AVGO:[236.9,.5]},
  tech:[
   {t:'09:40',src:'CNBC TECH',imp:'med',sent:'bull',tk:['NVDA','AVGO'],pts:14,hl:'AI capex checks steady; semi names grind higher on quiet volume.',sum:'Trend tape. Pullbacks to the 20 MA are the entries, not breakouts.'},
   {t:'08:20',src:'THE VERGE',imp:'low',sent:'bull',tk:['AAPL'],pts:8,hl:'AAPL services momentum continues; no negative checks overnight.',sum:'Slow and steady lift under the index.'},
   {t:'07:05',src:'WIRED',imp:'low',sent:'neut',tk:['MSFT','GOOGL'],pts:3,hl:'Cloud pricing stable; enterprise budgets unchanged into Q1.',sum:'Neutral. Nothing to fade here.'}],
  news:[{t:'10:05',tag:'VOL',imp:'low',txt:'VXN 15.2 (+0.8%) — quiet tape, trend structure intact.',sub:'tier-0'},
   {t:'09:40',tag:'TECH',imp:'med',txt:'Semis grind higher on steady AI capex checks.',sub:'see Tech News -2'},
   {t:'09:30',tag:'DATA',imp:'low',txt:'Open orderly, no gap. Daily S/R respected.',sub:'grind higher'}]},
 building:{label:'FEAR BUILDING',vxn:21.6,vxnD:4.2,dxy:105.9,dxyD:.3,y10:5.04,y10D:.03,
  nq:28050,gap:[28020,28200],low:27980,supply:28200,vol5:20,
  k5:[[0,28200],[.3,28160],[.6,28080],[.8,27980],[1,28050]],kD:[[0,27200],[.7,28300],[1,28050]],volD:150,
  regime:'<b>DISTRIBUTION.</b> Fear building WITH a fading tape + firm dollar + rising yields = classic risk-off. Shorts on pullbacks to the 20/200 MA are aligned; longs only at daily support.',
  corr:{ES:.95,VXN:-.88,DXY:-.45,'10Y':-.3,GC:.25,CL:-.3,BTC:.35},
  im:{ES:6960,ESd:-.4,GC:2755,GCd:.4,CL:71.2,CLd:-.6,BTC:96200,BTCd:-.9},
  watch:{NVDA:[147.5,-.9],AAPL:[243.6,-.3],MSFT:[450.2,-.5],AMZN:[227.1,-.7],GOOGL:[195.8,-.6],META:[608.9,-.9],TSLA:[418.2,-1.4],AVGO:[233.8,-.8]},
  tech:[
   {t:'09:55',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['NVDA'],pts:-16,hl:'Semi orders show first signs of digestion; channel checks trim Q1 builds.',sum:'Distribution tape. Short pullbacks into the 20/200 MA, do not chase breaks.'},
   {t:'08:35',src:'REUTERS TECH',imp:'med',sent:'bear',tk:['TSLA'],pts:-12,hl:'TSLA price-target trims stack up; high-beta weakness persists.',sum:'−1.4%. Beta drag in a fading tape.'},
   {t:'07:15',src:'CNBC TECH',imp:'med',sent:'neut',tk:['MSFT'],pts:-4,hl:'MSFT slips with the tape despite intact fundamentals.',sum:'Sympathy selling, not a thesis change.'}],
  news:[{t:'10:10',tag:'VOL',imp:'med',txt:'VXN 21.6 (+4.2%) — fear building, trend down.',sub:'tier-1: short pullbacks'},
   {t:'09:55',tag:'TECH',imp:'high',txt:'Semi channel checks trim Q1 builds — distribution signal.',sub:'see Tech News -2'},
   {t:'09:45',tag:'RATES',imp:'med',txt:'10Y +3bp to 5.04%, DXY +0.3 — pressure on duration & growth.',sub:'risk-off combo'}]},
 capit:{label:'CAPITULATION',vxn:33.8,vxnD:14.6,dxy:106.6,dxyD:.6,y10:4.88,y10D:-.13,
  nq:27310,gap:[27600,28100],low:27180,supply:27600,vol5:46,
  k5:[[0,28100],[.25,27900],[.5,27600],[.7,27350],[.85,27180],[1,27310]],kD:[[0,27600],[.7,28200],[1,27310]],volD:260,
  regime:'<b>CAPITULATION.</b> VXN 33.8 (+14.6%) = extreme fear. THIS is where the old "do not short" rule belongs: late shorts get squeezed. No new shorts at the lows — mean-reversion longs only after a flush &amp; reclaim close.',
  corr:{ES:.97,VXN:-.93,DXY:-.1,'10Y':-.55,GC:.6,CL:-.5,BTC:.2},
  im:{ES:6740,ESd:-2.1,GC:2790,GCd:1.2,CL:69.4,CLd:-2.4,BTC:91800,BTCd:-4.2},
  watch:{NVDA:[138.4,-5.2],AAPL:[236.9,-2.4],MSFT:[436.8,-2.6],AMZN:[219.6,-3.1],GOOGL:[189.4,-2.8],META:[586.2,-3.6],TSLA:[391.7,-5.4],AVGO:[222.1,-4.1]},
  tech:[
   {t:'09:58',src:'REUTERS TECH',imp:'high',sent:'bear',tk:['NVDA','AVGO'],pts:-70,hl:'Semis in free-fall: NVDA −5.2%, AVGO −4.1% as forced de-risking hits AI names.',sum:'Capitulation tier. NO new shorts here — this is the hole the old rule protects you from.'},
   {t:'09:31',src:'BLOOMBERG TECH',imp:'high',sent:'bear',tk:['TSLA','META'],pts:-48,hl:'High-beta megas flush: TSLA −5.4%, META −3.6% on margin-call chatter.',sum:'Wait for the flush-and-reclaim close before any mean-reversion long.'},
   {t:'08:02',src:'WIRED',imp:'med',sent:'neut',tk:['AAPL','MSFT'],pts:-20,hl:'Even the defenders break: AAPL −2.4%, MSFT −2.6% as cash is raised everywhere.',sum:'When everything sells, correlations go to 1. Sizing and stops matter more than opinions.'}],
  news:[{t:'10:02',tag:'VOL',imp:'high',txt:'VXN 33.8 (+14.6%) — EXTREME fear. Capitulation tier active.',sub:'no new shorts at lows'},
   {t:'09:58',tag:'TECH',imp:'high',txt:'Semis free-fall: NVDA −5.2%, AVGO −4.1%. Forced de-risking.',sub:'see Tech News -2'},
   {t:'09:40',tag:'DATA',imp:'high',txt:'NQ flushes 27,180, −3% on the session. Stops hunted both sides.',sub:'wait reclaim close'}]},
 crush:{label:'VOL CRUSH',vxn:19.4,vxnD:-8.9,dxy:105.2,dxyD:-.4,y10:5.06,y10D:.05,
  nq:28520,gap:[28300,28400],low:28290,supply:28600,vol5:16,
  k5:[[0,28300],[.3,28290],[.6,28400],[.85,28480],[1,28520]],kD:[[0,27000],[.7,28100],[1,28520]],volD:130,
  regime:'<b>SQUEEZE / VOL CRUSH.</b> VXN −8.9% = fear unwinding, shorts covering. Gap filled and extended. Longs with trend; do NOT fade strength just because "it went up a lot."',
  corr:{ES:.96,VXN:-.85,DXY:-.35,'10Y':.2,GC:-.1,CL:.2,BTC:.6},
  im:{ES:7080,ESd:.9,GC:2722,GCd:-.4,CL:73.1,CLd:.9,BTC:101200,BTCd:2.3},
  watch:{NVDA:[152.6,2.4],AAPL:[247.9,.9],MSFT:[458.3,1.1],AMZN:[233.2,1.3],GOOGL:[200.2,1.0],META:[628.1,1.6],TSLA:[436.4,2.9],AVGO:[240.8,2.1]},
  tech:[
   {t:'09:44',src:'CNBC TECH',imp:'high',sent:'bull',tk:['NVDA','AVGO'],pts:38,hl:'Semi squeeze: NVDA +2.4%, AVGO +2.1% as shorts cover into the vol crush.',sum:'Gap filled and extended. Longs with trend; do not fade strength.'},
   {t:'08:50',src:'BLOOMBERG TECH',imp:'med',sent:'bull',tk:['TSLA'],pts:22,hl:'TSLA +2.9% — high-beta leads the squeeze as fear unwinds.',sum:'The names that dragged yesterday now lift hardest. Classic crush mechanics.'},
   {t:'07:20',src:'THE VERGE',imp:'low',sent:'bull',tk:['META','AMZN'],pts:14,hl:'Ad and commerce checks revise up; consumer fears look overdone.',sum:'Narrative flips fast in a crush. Respect the tape, not yesterday\'s headline.'}],
  news:[{t:'10:08',tag:'VOL',imp:'med',txt:'VXN 19.4 (−8.9%) — vol crush, gap fully filled.',sub:'shorts covering'},
   {t:'09:44',tag:'TECH',imp:'high',txt:'Semi squeeze: NVDA +2.4%, AVGO +2.1% as shorts cover.',sub:'see Tech News -2'},
   {t:'09:35',tag:'DATA',imp:'med',txt:'NQ reclaims 28,400 and holds — squeeze in progress.',sub:'longs with trend'}]}
};

function mulberry(a){return function(){a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296}}
function pathAt(k,t){for(let i=0;i<k.length-1;i++){const a=k[i],b=k[i+1];if(t>=a[0]&&t<=b[0]){const u=(t-a[0])/(b[0]-a[0]||1),s=u*u*(3-2*u);return a[1]+(b[1]-a[1])*s}}return k[k.length-1][1]}
function genCandles(k,n,vol,seed){const r=mulberry(seed);const out=[];let prev=pathAt(k,0);
 for(let i=0;i<n;i++){const t=i/(n-1),base=pathAt(k,t),close=base+(r()-.5)*vol,open=prev;
  const h=Math.max(open,close)+r()*vol*.6,l=Math.min(open,close)-r()*vol*.6;
  out.push({o:open,h,l,c:close,v:Math.round(300+r()*900*(1+Math.abs(close-open)/vol))});prev=close}
 return out}
function agg(c,f){const out=[];for(let i=0;i<c.length;i+=f){const g=c.slice(i,i+f);if(!g.length)break;
 out.push({o:g[0].o,h:Math.max(...g.map(x=>x.h)),l:Math.min(...g.map(x=>x.l)),c:g[g.length-1].c,v:g.reduce((s,x)=>s+x.v,0)})}return out}
function ma(c,p){const out=new Array(c.length).fill(null);let s=0;for(let i=0;i<c.length;i++){s+=c[i].c;if(i>=p)s-=c[i-p].c;if(i>=p-1)out[i]=s/p}return out}
function vwapArr(c){const out=[];let pv=0,vv=0;for(let i=0;i<c.length;i++){const tp=(c[i].h+c[i].l+c[i].c)/3;pv+=tp*c[i].v;vv+=c[i].v;out.push(vv?pv/vv:null)}return out}
function genLine(end,dPct,n,seed){const r=mulberry(seed);const start=end/(1+dPct/100);const out=[];let p=start;
 for(let i=0;i<n;i++){const t=i/(n-1);p=start+(end-start)*t+(r()-.5)*Math.abs(end-start||end*.01)*.35;out.push(p)}out[n-1]=end;return out}

/* ---------- live tape engine ---------- */
function liveKey(){return S.scenario+'|'+S.tf+'|'+seedSalt}
function barSec(){return S.tf==='5m'?12:S.tf==='15m'?20:S.tf==='1h'?30:45}
function getLive(){const k=liveKey();if(!liveStore[k]){const sc=SC[S.scenario];
  liveStore[k]={c:[],f:{o:sc.nq,h:sc.nq,l:sc.nq,c:sc.nq,v:140},el:0,seals:0}}
 return liveStore[k]}
function initMacro(){const sc=SC[S.scenario];macro={vxn:sc.vxn,vxnD:sc.vxnD,dxy:sc.dxy,dxyD:sc.dxyD,y10:sc.y10,y10D:sc.y10D}}
function liveVals(){const sc=SC[S.scenario];return macro||{vxn:sc.vxn,vxnD:sc.vxnD,dxy:sc.dxy,dxyD:sc.dxyD,y10:sc.y10,y10D:sc.y10D}}
function sealBar(L){L.c.push({o:L.f.o,h:L.f.h,l:L.f.l,c:L.f.c,v:Math.round(L.f.v)});
 if(L.c.length>600)L.c.shift();
 L.f={o:L.f.c,h:L.f.c,l:L.f.c,c:L.f.c,v:90};L.el=0;L.seals++}
function doTick(dt){const L=getLive(),sc=SC[S.scenario];
 const vol=sc.vol5*S.tvol;
 const drift=(Math.random()-.5)*vol*.22*dt + (sc.nq-L.f.c)*.004*dt;
 L.f.c=clamp(L.f.c+drift,sc.nq-vol*7,sc.nq+vol*7);
 L.f.h=Math.max(L.f.h,L.f.c);L.f.l=Math.min(L.f.l,L.f.c);L.f.v+=Math.random()*55*dt;
 L.el+=dt;
 if(L.el>=barSec())sealBar(L);
 if(macro){
  macro.vxn=clamp(macro.vxn+(Math.random()-.5)*.06*dt,8,40);
  macro.vxnD=clamp(macro.vxnD+(Math.random()-.5)*.05*dt,-20,25);
  macro.dxy=clamp(macro.dxy+(Math.random()-.5)*.012*dt,95,115);
  macro.dxyD=clamp(macro.dxyD+(Math.random()-.5)*.006*dt,-3,3);
  macro.y10=clamp(macro.y10+(Math.random()-.5)*.0025*dt,3,7);
  macro.y10D=clamp(macro.y10D+(Math.random()-.5)*.0012*dt,-.5,.5);
 }
}
function tickUI(){const L=getLive();const rem=Math.max(0,barSec()-L.el);
 $('#sealIn').textContent=rem.toFixed(1)+'s';
 $('#sealBar').style.width=(L.el/barSec()*100)+'%';
 $('#sealCt').textContent=L.seals;
 $('#barCd').innerHTML='next bar <b>'+rem.toFixed(0)+'s</b>';
 const price=L.f.c;
 if(lastLivePrice!==null&&price!==lastLivePrice)tickFlash=price>lastLivePrice?1:-1;
 lastLivePrice=price;
 drawMain();renderTiles();
 const t=engine().tier+(S.mode==='legacy'?9:0);
 if(t!==lastTier)renderVerdict();
}

let cache={};
function baseSeries(){const key=S.scenario+'|'+S.tf+'|'+seedSalt;if(cache[key])return cache[key];
 const sc=SC[S.scenario];let full,tfMin;
 if(S.tf==='D'){full=genCandles(sc.kD,260,sc.volD,7+seedSalt);tfMin=1440}
 else{const b=genCandles(sc.k5,320,sc.vol5,13+seedSalt);const f=S.tf==='5m'?1:S.tf==='15m'?3:12;full=agg(b,f);tfMin=5*f}
 full[full.length-1].c=sc.nq;cache[key]={full,tfMin};return cache[key]}
function series(){const bs=baseSeries();const L=liveStore[liveKey()];
 let full=bs.full;
 if(L&&(L.c.length||L.f))full=full.concat(L.c,[L.f]);
 const m20=ma(full,20),m200=ma(full,200),vw=vwapArr(full);
 const N=S.tf==='D'?130:S.tf==='1h'?Math.min(150,full.length):150;const st=Math.max(0,full.length-N);
 return{c:full.slice(st),m20:m20.slice(st),m200:m200.slice(st),vw:vw.slice(st),tfMin:bs.tfMin}}

function engine(){const sc=SC[S.scenario],lv=liveVals(),v=lv.vxn,d=lv.vxnD;
 const squeeze=lv.y10D<0&&lv.dxyD<0;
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
  body='Hard stop reached. Platform rules override every signal. Close the charts, journal the session, come back tomorrow.';
  shortP='NO TRADES';longP='NO TRADES';T.push(['block','DLL/DTP override active']);}
 else if(pre){color='var(--amber)';icon='⏳';title='PRE-10:00 LOCK — OBSERVE ONLY';
  body='Your rulebook: no trades before 10:00 AM EST. The 9:30 open fakeout and the 10:00 data print happen inside this window. Mark levels, touch nothing.';
  shortP='LOCKED';longP='LOCKED';T.push(['warn','sim clock '+fmtTime(S.simMin)+' < 10:00']);}
 else if(S.mode==='legacy'){
  if(e.d>5){color='var(--bear)';icon='🚨';title='VXN SPIKING (+'+fmt(e.d,2)+'%) — Extreme fear surging. Do not short NQ.';
   body='LEGACY BLANKET RULE (the bug): one Δ% threshold, no level check, no context. It fires at VXN '+fmt(e.v,1)+' — elevated, not extreme — and blocks the side the trend is on. Switch to Fixed mode.';
   shortP='BLOCKED (blanket)';longP='unrestricted';T.push(['block','legacy: Δ'+fmt(e.d,1)+'% > 5% → block ALL shorts']);}
  else{color='var(--bull)';icon='✅';title='No fear alert (legacy)';body='Δ below the 5% blanket threshold. Legacy mode is blind to everything else.';shortP='allowed';longP='allowed';}
 }
 else if(S.mode==='momentum'){
  color=e.d>3?'var(--bear)':'var(--bull)';icon=e.d>3?'🐻':'';
  title=e.d>3?'BEARISH MOMENTUM — SHORT BIAS':'CALM / BULLISH BIAS';
  body='Pure-momentum mode: fear rising = short bias. Useful directionally, but it will happily short the hole at capitulation — no exhaustion guard. Fixed mode is safer for your rulebook.';
  shortP=e.d>3?'aggressive':'neutral';longP=e.d>3?'counter-trend':'with trend';
  T.push(['warn','no capitulation guard in this mode']);
 }
 else{
  const names=['CALM — TREND PLAYBOOK LIVE','FEAR BUILDING — SHORTS ALIGNED','VOL SPIKE — SHORT RETESTS ONLY','CAPITULATION — NO NEW SHORTS AT LOWS'];
  const icons=['🟢','','','🟣'];
  color=TIER_COLS[e.tier];icon=icons[e.tier];title=names[e.tier];
  if(e.tier===0){body='VXN '+fmt(e.v,1)+' (Δ'+fmt(e.d,1)+'%) = quiet tape. Trade pullbacks in the direction of the 200 MA on the 5-min; daily S/R checked first.';
   shortP='with trend';longP='with trend';play=['Pullback to 20 MA + rejection candle → enter.','Stop = market structure; >25 pts → 1 MNQ.'];
   T.push(['ok','VXN '+fmt(e.v,1)+' < 18 & Δ small → calm']);}
  if(e.tier===1){body='Fear is rising WITH the downtrend — that confirms momentum, it does not forbid shorts. Short pullbacks into the 20/200 MA; do not chase breaks.';
   shortP='pullbacks only';longP='daily S/R only';play=['Short retest of '+fmt(sc.gap[0],0)+' / 20 MA with rejection.','No market orders into extension.'];
   T.push(['ok','fear rising with trend → tier 1']);}
  if(e.tier===2){body='Δ+'+fmt(e.d,2)+'% with VXN '+fmt(e.v,1)+' (< '+S.extreme+' extreme) = ELEVATED, not capitulation. Shorts are valid — but only on retests of broken levels ('+fmt(sc.gap[0],0)+' / '+fmt(sc.low+67,0)+'). Whipsaw risk is up: 1 MNQ, 25-pt stops, no shorting at the lows.';
   shortP='RETESTS ONLY · 1 MNQ';longP=S.meanRev?'flush-&-reclaim at '+fmt(sc.low,0):'counter-trend, tight';
   play=['Short: rejection at '+fmt(sc.gap[0],0)+'–'+fmt(sc.supply,0)+' after 10:05.','Long (mean-rev): 5-min close back above '+fmt(sc.low,0)+' after a flush.','Never enter during the spike candle.'];
   T.push(['ok','Δ'+fmt(e.d,1)+'% ≥ spike '+S.spike+'% → tier ≥ 2']);
   T.push(['ok','VXN '+fmt(e.v,1)+' < extreme '+S.extreme+' → NOT capitulation']);}
  if(e.tier===3){body='VXN '+fmt(e.v,1)+' / Δ'+fmt(e.d,1)+'% = EXTREME fear. This is where late shorts get squeezed — the old "do not short" message correctly lives HERE. No new shorts at the lows; mean-reversion longs only after a flush & reclaim close.';
   shortP='NO NEW SHORTS AT LOWS';longP='after reclaim close';play=['Wait: flush below '+fmt(sc.low,0)+' then 5-min reclaim close.','Long stop below flush low; >25 pts → skip or tighten.','Shorts resume only on a retest of '+fmt(sc.supply,0)+'.'];
   T.push(['block','VXN ≥ '+S.extreme+' OR Δ ≥ '+fmt(S.spike*2.4,1)+'% → capitulation']);}
  if(e.squeeze)T.push(['warn','10Y↓ + DXY↓ → bad-news-good-news squeeze risk']);
  if(e.nearLow)T.push(['warn','price near session low → extension filter ON']);
  if(S.meanRev)T.push(['info','mean-reversion weeks: prefer reclaim longs over chasing']);
  if(spent)T.push(['block','2 bullets spent → observe only']);
 }
 if(S.stop>25)T.push(['info','stop '+S.stop+' pts > 25 → size locked to 1 MNQ']);
 return{color,title,body,shortP,longP,play,T,icon,e};
}

function renderVerdict(){const v=verdict();const el=$('#verdict');
 el.style.color=v.color;el.style.borderColor=v.color;
 el.style.background='linear-gradient(180deg,var(--panel),var(--panel2))';
 el.style.boxShadow='0 0 34px -8px '+v.color;
 let h='<div class="vhead"><span class="vicon">'+v.icon+'</span><h2>'+v.title+'</h2><span class="vtag">'+S.mode.toUpperCase()+' MODE</span></div><p>'+v.body+'</p>';
 if(S.mode==='fixed'){h+='<div class="ladder">'+TIER_NAMES.map((n,i)=>{
   const on=i===v.e.tier;
   return '<span class="lad'+(on?' on':'')+'" style="'+(on?'background:'+TIER_COLS[i]+';border-color:'+TIER_COLS[i]+';color:#05070d':'')+'">'+n+'</span>'}).join('')+'</div>';}
 h+='<div class="policies"><span class="pol"><b style="color:var(--bear)">SHORT:</b> '+v.shortP+'</span><span class="pol"><b style="color:var(--bull)">LONG:</b> '+v.longP+'</span><span class="pol"><b style="color:var(--cyan)">SIZE:</b> '+(S.stop>25?1:S.ct)+' MNQ · '+S.stop+'pt</span></div>';
 if(v.play.length)h+='<ul class="playbook">'+v.play.map(p=>'<li>'+p+'</li>').join('')+'</ul>';
 if(v.T.length)h+='<div class="trace">'+v.T.map(t=>'<span class="tr '+t[0]+'">'+t[1]+'</span>').join('')+'</div>';
 el.innerHTML=h;
 const t=v.e.tier+(S.mode==='legacy'?9:0);
 if(lastTier!==null&&t!==lastTier){ping(660);setTimeout(function(){ping(880)},120);}
 lastTier=t;
}

const dpr=()=>Math.min(2,window.devicePixelRatio||1);
function sizeCanvas(cv,fixedH){const w=cv.parentElement.clientWidth,h=fixedH||cv.parentElement.clientHeight||44;
 cv.width=Math.max(1,Math.round(w*dpr()));cv.height=Math.max(1,Math.round(h*dpr()));
 cv.style.width=w+'px';cv.style.height=h+'px';
 const ctx=cv.getContext('2d');ctx.setTransform(dpr(),0,0,dpr(),0,0);return{ctx,w,h}}
let mouse=null;
function drawMain(){const cv=$('#nqChart');const{ctx,w,h}=sizeCanvas(cv);const sc=SC[S.scenario];const sr=series();
 const c=sr.c,N=c.length,padR=64,padB=20,padT=8,volH=h*.15,plotW=w-padR-8,plotH=h-padB-volH-padT;
 let mn=Math.min(...c.map(x=>x.l)),mx=Math.max(...c.map(x=>x.h));
 if(S.guides&&S.tf!=='D'){mx=Math.max(mx,sc.gap[1]*1.001);mn=Math.min(mn,sc.low*.999)}
 const pad=(mx-mn)*.04;mn-=pad;mx+=pad;
 const X=i=>8+plotW*(i+.5)/N,Y=p=>padT+plotH*(1-(p-mn)/(mx-mn));
 ctx.clearRect(0,0,w,h);
 ctx.font='10px IBM Plex Mono';ctx.fillStyle='#5b6b8c';ctx.strokeStyle='rgba(29,42,68,.7)';ctx.lineWidth=1;
 for(let g=0;g<=4;g++){const p=mn+(mx-mn)*g/4,y=Y(p);ctx.beginPath();ctx.moveTo(8,y);ctx.lineTo(w-padR,y);ctx.stroke();ctx.fillText(fmt(p,0),w-padR+6,y+3)}
 if(S.guides&&S.tf!=='D'){
  ctx.fillStyle='rgba(228,85,247,.08)';ctx.fillRect(8,Y(sc.gap[1]),plotW,Y(sc.gap[0])-Y(sc.gap[1]));
  ctx.strokeStyle='rgba(228,85,247,.45)';ctx.setLineDash([5,4]);ctx.strokeRect(8,Y(sc.gap[1]),plotW,Y(sc.gap[0])-Y(sc.gap[1]));ctx.setLineDash([]);
  ctx.fillStyle='rgba(228,85,247,.8)';ctx.fillText('GAP '+fmt(sc.gap[0],0)+'–'+fmt(sc.gap[1],0),14,Y(sc.gap[1])+12);
  const lv=[[sc.gap[0],'#39c6ff','open'],[sc.low,'#3ddc84','low'],[sc.supply,'#ff5470','supply']];
  lv.forEach(l=>{ctx.strokeStyle=l[1];ctx.setLineDash([3,4]);ctx.beginPath();ctx.moveTo(8,Y(l[0]));ctx.lineTo(w-padR,Y(l[0]));ctx.stroke();ctx.setLineDash([]);ctx.fillStyle=l[1];ctx.fillText(l[2],12,Y(l[0])-3)});
 }
 const vmx=Math.max(...c.map(x=>x.v));
 c.forEach((x,i)=>{const bw=Math.max(1.5,plotW/N*.66);ctx.fillStyle=x.c>=x.o?'rgba(61,220,132,.35)':'rgba(255,84,112,.35)';
  const vh=volH*x.v/vmx;ctx.fillRect(X(i)-bw/2,h-padB-vh,bw,vh)});
 if(S.candles){c.forEach((x,i)=>{const bw=Math.max(1.5,plotW/N*.66),up=x.c>=x.o,col=up?'#3ddc84':'#ff5470';
  ctx.strokeStyle=col;ctx.beginPath();ctx.moveTo(X(i),Y(x.h));ctx.lineTo(X(i),Y(x.l));ctx.stroke();
  ctx.fillStyle=col;ctx.fillRect(X(i)-bw/2,Y(Math.max(x.o,x.c)),bw,Math.max(1,Math.abs(Y(x.o)-Y(x.c))))})}
 else{ctx.beginPath();c.forEach((x,i)=>i?ctx.lineTo(X(i),Y(x.c)):ctx.moveTo(X(i),Y(x.c)));
  ctx.strokeStyle='#39c6ff';ctx.lineWidth=2;ctx.shadowColor='rgba(57,198,255,.5)';ctx.shadowBlur=8;ctx.stroke();ctx.shadowBlur=0;ctx.lineWidth=1;
  ctx.lineTo(X(N-1),h-padB-volH);ctx.lineTo(X(0),h-padB-volH);ctx.closePath();
  const g=ctx.createLinearGradient(0,padT,0,h-padB);g.addColorStop(0,'rgba(57,198,255,.22)');g.addColorStop(1,'rgba(57,198,255,0)');ctx.fillStyle=g;ctx.fill()}
 const drawMA=(arr,col)=>{ctx.strokeStyle=col;ctx.lineWidth=1.6;ctx.beginPath();let st=false;
  arr.forEach((p,i)=>{if(p==null)return;st?ctx.lineTo(X(i),Y(p)):ctx.moveTo(X(i),Y(p));st=true});ctx.stroke();ctx.lineWidth=1};
 if(S.ma20)drawMA(sr.m20,'#e9edf6');if(S.ma200)drawMA(sr.m200,'#ff5470');
 if(S.vwap)drawMA(sr.vw,'#f5d76e');
 // forming candle glow
 const L=liveStore[liveKey()];
 if(L&&S.live){const i=N-1,x=c[i],up=x.c>=x.o,col=up?'#3ddc84':'#ff5470';
  ctx.save();ctx.shadowColor=col;ctx.shadowBlur=14;ctx.strokeStyle=col;ctx.lineWidth=1.4;
  ctx.strokeRect(X(i)-Math.max(2,plotW/N*.4),Y(Math.max(x.o,x.c))-1,Math.max(4,plotW/N*.8),Math.max(2,Math.abs(Y(x.o)-Y(x.c)))+2);
  ctx.restore();}
 ctx.fillStyle='#5b6b8c';
 for(let i=0;i<N;i+=Math.ceil(N/6)){let lbl;
  if(S.tf==='D'){const d=new Date(2026,11,22);d.setDate(d.getDate()-(N-1-i));lbl=d.toLocaleDateString('en-US',{month:'short',day:'numeric'})}
  else{let m=(S.simMin-(N-1-i)*sr.tfMin)%1440;if(m<0)m+=1440;lbl=fmtTime(m)}
  ctx.fillText(lbl,X(i)-14,h-6)}
 const last=c[N-1],up=last.c>=last.o,ly=Y(last.c);
 // last price line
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
  tip.style.display='block';tip.innerHTML='O '+fmt(x.o,2)+' H '+fmt(x.h,2)+'<br>L '+fmt(x.l,2)+' C '+fmt(x.c,2)+'<br>V '+Math.round(x.v)+' · '+fmt(p,0);
  tip.style.left=clamp(mouse.x+14,4,w-150)+'px';tip.style.top=clamp(mouse.y-40,4,h-80)+'px';
 }else tip.style.display='none';
}
function drawSpark(cv,data,col){const{ctx,w,h}=sizeCanvas(cv,44);const mn=Math.min(...data),mx=Math.max(...data);
 const X=i=>w*i/(data.length-1),Y=p=>h-3-(h-6)*(p-mn)/((mx-mn)||1);
 ctx.clearRect(0,0,w,h);ctx.beginPath();data.forEach((p,i)=>i?ctx.lineTo(X(i),Y(p)):ctx.moveTo(X(i),Y(p)));
 ctx.strokeStyle=col;ctx.lineWidth=1.6;ctx.stroke();
 ctx.lineTo(w,h);ctx.lineTo(0,h);ctx.closePath();
 const g=ctx.createLinearGradient(0,0,0,h);g.addColorStop(0,col+'44');g.addColorStop(1,col+'00');ctx.fillStyle=g;ctx.fill()}

function renderTiles(){const sc=SC[S.scenario],lv=liveVals();
 const t=[['NQ / MNQ',liveStore[liveKey()]?liveStore[liveKey()].f.c:sc.nq,2,(sc.nq-sc.gap[1])/sc.gap[1]*100,'#39c6ff'],
  ['VXN · NASDAQ VOL',lv.vxn,2,lv.vxnD,'#e455f7'],['DXY',lv.dxy,2,lv.dxyD,'#f5d76e'],['US 10Y',lv.y10,2,lv.y10D*100,'#3ddc84']];
 $('#tiles').innerHTML=t.map((x,i)=>{const cls=x[3]>0.001?'up':x[3]<-0.001?'dn':'fl';
  return '<div class="tile d'+(i+1)+'"><div class="sym">'+x[0]+'</div><div class="val">'+fmt(x[1],x[2])+(x[0]==='US 10Y'?'%':'')+'</div><div class="chg '+cls+'">'+(x[3]>0?'▲ +':'▼ ')+fmt(x[3],2)+(x[0]==='US 10Y'?' bp':'%')+'</div><canvas id="sp'+i+'"></canvas></div>'}).join('');
 t.forEach((x,i)=>{const col=x[0].indexOf('VXN')===0?'#e455f7':x[3]>=0?'#3ddc84':'#ff5470';
  drawSpark($('#sp'+i),genLine(x[1],x[3],70,31+i+seedSalt),col)});
 renderGauge();
}
function renderGauge(){const lv=liveVals();let g=$('#gaugeCard');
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
 const deg=clamp(lv.vxn,0,40)/40*180;
 $('#needle').style.transform='rotate('+deg+'deg)';
 $('#gval').textContent=fmt(lv.vxn,2);$('#gval').style.color=lv.vxn>=30?'var(--mag)':lv.vxn>=26?'var(--bear)':lv.vxn>=18?'var(--amber)':'var(--bull)';
 $('#gdelta').textContent=(lv.vxnD>=0?'▲ +':'▼ ')+fmt(lv.vxnD,2)+'% today';
 $('#gdelta').className='gdelta '+(lv.vxnD>=0?'dn':'up');
}
let newsF='all',newsQ='';
function renderNews(){const sc=SC[S.scenario];
 const items=sc.news.filter(n=>(newsF==='all'||n.imp===newsF||n.tag===newsF)&&n.txt.toLowerCase().includes(newsQ));
 $('#newsList').innerHTML=items.length?items.map((n,i)=>'<div class="news" style="animation-delay:'+(i*.05)+'s"><span class="t">'+n.t+'</span><div class="txt">'+n.txt+'<small>'+n.tag+' · '+n.sub+'</small></div><span class="imp '+n.imp+'">'+n.imp.toUpperCase()+'</span></div>').join(''):'<div class="news"><span class="t">—</span><div class="txt">No items match this filter.</div><span class="imp low">EMPTY</span></div>';
}
function renderInter(){const sc=SC[S.scenario];
 const rows=[['NQ',sc.nq,(sc.nq-sc.gap[1])/sc.gap[1]*100,1],['ES',sc.im.ES,sc.im.ESd,sc.corr.ES],
  ['VXN',sc.vxn,sc.vxnD,sc.corr.VXN],['DXY',sc.dxy,sc.dxyD,sc.corr.DXY],['10Y',sc.y10,sc.y10D*100,sc.corr['10Y']],
  ['GOLD',sc.im.GC,sc.im.GCd,sc.corr.GC],['CRUDE',sc.im.CL,sc.im.CLd,sc.corr.CL],['BTC',sc.im.BTC,sc.im.BTCd,sc.corr.BTC]];
 $('#imGrid').innerHTML=rows.map(r=>{const c=r[3],col=c>=0?'var(--bull)':'var(--bear)';
  return '<div class="im"><div class="sym">'+r[0]+'</div><div class="val '+(r[2]>=0?'up':'dn')+'">'+fmt(r[1],r[0]==='BTC'?0:2)+'</div><div class="chg '+(r[2]>=0?'up':'dn')+'" style="font-family:var(--mono);font-size:11px">'+(r[2]>=0?'+':'')+fmt(r[2],2)+'%</div><div class="corr"><div class="bar"><i style="width:'+Math.abs(c)*100+'%;background:'+col+'"></i></div><small>ρ to NQ '+(c>=0?'+':'')+c.toFixed(2)+'</small></div></div>'}).join('');
 $('#regime').innerHTML=sc.regime;
}

function techId(i){return S.scenario+':'+i}
function contrib(tk){const sc=SC[S.scenario];const w=NDXW[tk]||0;const c=sc.watch[tk]?sc.watch[tk][1]:0;
 return Math.round(sc.nq*w/100*c/100)}
function renderTech(){const sc=SC[S.scenario];
 if(lastTechSc!==S.scenario){techTk=null;techSrc='all';lastTechSc=S.scenario}
 $('#techWatch').innerHTML=Object.keys(sc.watch).map(tk=>{const w=sc.watch[tk];
  return '<div class="wchip'+(techTk===tk?' on':'')+'" data-wtk="'+tk+'"><div class="tk">'+tk+'</div><div class="px">'+fmt(w[0],2)+'</div><div class="cg '+(w[1]>=0?'up':'dn')+'">'+(w[1]>=0?'+':'')+fmt(w[1],1)+'%</div></div>'}).join('');
 const srcs=Array.from(new Set(sc.tech.map(n=>n.src)));
 const sel=$('#techSrc');
 sel.innerHTML='<option value="all">All sources</option>'+srcs.map(s=>'<option value="'+s+'">'+s+'</option>').join('');
 sel.value=srcs.includes(techSrc)?techSrc:'all';techSrc=sel.value;
 let items=sc.tech.map((n,i)=>Object.assign({id:techId(i),idx:i},n));
 items=items.filter(n=>{
  if(techTk&&n.tk.indexOf(techTk)<0)return false;
  if(techSrc!=='all'&&n.src!==techSrc)return false;
  if(techF==='high'&&n.imp!=='high')return false;
  if(techF==='bull'&&n.sent!=='bull')return false;
  if(techF==='bear'&&n.sent!=='bear')return false;
  if(techF==='saved'&&!saved[n.id])return false;
  if(techQ&&(n.hl+' '+n.sum+' '+n.tk.join(' ')).toLowerCase().indexOf(techQ)<0)return false;
  return true});
 const impR={high:0,med:1,low:2};
 if(techSort==='new')items.sort((a,b)=>b.t.localeCompare(a.t));
 if(techSort==='imp')items.sort((a,b)=>impR[a.imp]-impR[b.imp]||b.t.localeCompare(a.t));
 if(techSort==='pts')items.sort((a,b)=>Math.abs(b.pts)-Math.abs(a.pts));
 const all=sc.tech;const nb=all.filter(n=>n.sent==='bull').length,nn=all.filter(n=>n.sent==='neut').length,ns=all.filter(n=>n.sent==='bear').length;
 const tot=Math.max(1,all.length);
 $('#sentBar').innerHTML='<i class="sb" style="width:'+(nb/tot*100)+'%"></i><i class="sn" style="width:'+(nn/tot*100)+'%"></i><i class="sr" style="width:'+(ns/tot*100)+'%"></i>';
 $('#sentBull').innerHTML='<span class="up">▲ '+nb+' bullish</span>';
 $('#sentNeut').textContent=nn+' neutral';
 $('#sentBear').innerHTML='<span class="dn">'+ns+' bearish ▼</span>';
 const scSaved=Object.keys(saved).filter(k=>k.indexOf(S.scenario+':')===0&&saved[k]).length;
 $('#savedCt').textContent=scSaved?('('+scSaved+')'):'';
 let drag=0;Object.keys(sc.watch).forEach(tk=>{drag+=contrib(tk)});
 const dEl=$('#techDrag');dEl.textContent='MEGA-CAP TAPE: '+(drag>=0?'+':'')+drag+' pts NQ';
 dEl.style.color=drag>=0?'var(--bull)':'var(--bear)';
 $('#techList').innerHTML=items.length?items.map((n,i)=>{
  const pcls=n.pts>0?'pos':n.pts<0?'neg':'zero';
  const scls=n.sent==='bull'?'bull':n.sent==='bear'?'bear':'neut';
  const stxt=n.sent==='bull'?'BULL':n.sent==='bear'?'BEAR':'NEUT';
  return '<div class="tcard" style="animation-delay:'+(i*.04)+'s"><div class="th"><span class="tt">'+n.t+'</span><div class="hl">'+n.hl+'</div><button class="star'+(saved[n.id]?' on':'')+'" data-star="'+n.id+'" title="Save headline">'+(saved[n.id]?'★':'☆')+'</button></div><div class="sum">'+n.sum+'</div><div class="meta"><span class="src">'+n.src+'</span><span class="imp '+n.imp+'">'+n.imp.toUpperCase()+'</span><span class="sbadge '+scls+'">'+stxt+'</span><span class="pts '+pcls+'">'+(n.pts>0?'+':'')+n.pts+' pts NQ</span>'+n.tk.map(tk=>'<button class="tkchip" data-tk="'+tk+'">'+tk+'</button>').join('')+'</div></div>'}).join('')
 :'<div class="tcard"><div class="th"><span class="tt">—</span><div class="hl">No headlines match this filter.</div></div><div class="sum">Clear a chip, the ticker, or the search to see the feed again.</div></div>';
 const rows=Object.keys(NDXW).map(tk=>({tk,w:NDXW[tk],c:sc.watch[tk][1],p:contrib(tk)}));
 const mx=Math.max(1,...rows.map(r=>Math.abs(r.p)));
 rows.sort((a,b)=>a.p-b.p);
 $('#techWeights').innerHTML=rows.map(r=>'<div class="wrow"><span style="color:var(--cyan)">'+r.tk+'</span><span style="color:var(--dim)">'+fmt(r.w,1)+'%</span><span class="'+(r.c>=0?'up':'dn')+'">'+(r.c>=0?'+':'')+fmt(r.c,1)+'%</span><span class="bar"><i style="width:'+(Math.abs(r.p)/mx*100)+'%;background:'+(r.p>=0?'var(--bull)':'var(--bear)')+'"></i></span><span class="pp '+(r.p>=0?'up':'dn')+'">'+(r.p>=0?'+':'')+r.p+' pts</span></div>').join('');
 const worst=rows[0],best=rows[rows.length-1];
 $('#techNote').innerHTML='<b>DESK READ:</b> '+worst.tk+' is the biggest drag ('+worst.p+' pts) and '+best.tk+' the biggest lift ('+(best.p>=0?'+':'')+best.p+' pts). Net mega-cap contribution ≈ '+(drag>=0?'+':'')+drag+' pts on NQ — '+(drag<0?'the tech tape confirms the downside; retests remain the play, not chases.':'the tech tape is lifting; do not fade strength into a crush.')+' Weights are approximate NDX shares; contribution = NQ × weight × move.';
}

function fmtTime(m){const h=Math.floor(m/60),mm=m%60;return String(h).padStart(2,'0')+':'+String(mm).padStart(2,'0')}
function renderRisk(){$('#stopIn').value=S.stop;$('#ctIn').value=S.ct;$('#pnlIn').value=S.pnl;
 $('#sizeNote').textContent=(S.stop>25?1:S.ct)+' MNQ'+(S.stop>25?' (auto)':'');
 $('#b0').classList.toggle('used',S.bullets[0]);$('#b1').classList.toggle('used',S.bullets[1]);
 const left=2-S.bullets.filter(Boolean).length;$('#bulletNote').textContent=left+' left';
 const dll=clamp(-S.pnl,0,500),dtp=clamp(S.pnl,0,750);
 $('#dllBar').style.width=(dll/500*100)+'%';$('#dtpBar').style.width=(dtp/750*100)+'%';
 $('#dllTxt').textContent='−$'+dll;$('#dtpTxt').textContent='+$'+dtp;
}
function renderSession(){const m=S.simMin;$('#clock').textContent=fmtTime(m)+':'+String(new Date().getSeconds()).padStart(2,'0')+' EST';
 $('#timeOut').textContent=fmtTime(m);
 const p=$('#sessionPill');
 if(m<570){p.textContent='PRE-OPEN';p.className='pill lock'}
 else if(m<600){p.textContent='OPEN VOL · NO TRADES';p.className='pill lock'}
 else if(m<605){p.textContent='DATA WINDOW';p.className='pill data'}
 else if(m<960){p.textContent='LIVE · RULES ON';p.className='pill live'}
 else{p.textContent='CLOSED';p.className='pill'}
}
function renderLiveUI(){const lp=$('#livePill');
 lp.className='pill '+(S.live?'live':'warn');
 lp.innerHTML='<i style="display:inline-block;width:6px;height:6px;border-radius:50%;background:currentColor;margin-right:6px;'+(S.live?'animation:blink 1s infinite':'')+'"></i>'+(S.live?'LIVE':'PAUSED');
 $('#pauseBtn').textContent=S.live?'⏸':'▶';
 const b=$('#liveBadge');b.className='livebadge'+(S.live?'':' paused');b.innerHTML='<i></i>'+(S.live?'LIVE':'PAUSED');
}

function ping(f){if(!S.sound)return;try{audio=audio||new (window.AudioContext||window.webkitAudioContext)();
 const o=audio.createOscillator(),g=audio.createGain();o.type='sine';o.frequency.value=f;
 g.gain.setValueAtTime(.0001,audio.currentTime);g.gain.exponentialRampToValueAtTime(.08,audio.currentTime+.02);
 g.gain.exponentialRampToValueAtTime(.0001,audio.currentTime+.25);
 o.connect(g).connect(audio.destination);o.start();o.stop(audio.currentTime+.3)}catch(e){}}
function toast(msg,undo){const t=document.createElement('div');t.className='toast';t.innerHTML='<span>'+msg+'</span>';
 if(undo){const b=document.createElement('button');b.textContent='UNDO';b.onclick=function(){undo();t.remove()};t.appendChild(b)}
 $('#toasts').appendChild(t);setTimeout(function(){t.remove()},4200)}
function download(name,url){try{const a=document.createElement('a');a.download=name;a.href=url;a.rel='noopener';
 document.body.appendChild(a);a.click();a.remove();}catch(e){try{window.open(url,'_blank')}catch(e2){}}}

function update(regen){if(regen)cache={};renderVerdict();renderTiles();drawMain();renderNews();renderTech();renderInter();renderRisk();renderSession();renderLiveUI();$('#tfLabel').textContent=S.tf==='D'?'Daily':S.tf}

const scenWrap=$('#scenBtns');
Object.keys(SC).forEach(k=>{const b=document.createElement('button');b.textContent=SC[k].label;b.dataset.k=k;
 b.onclick=function(){S.scenario=k;initMacro();lastLivePrice=null;syncScen();update(true);ping(520)};scenWrap.appendChild(b)});
function syncScen(){$$('#scenBtns button').forEach(b=>b.classList.toggle('on',b.dataset.k===S.scenario))}
$('#modeSel').onchange=e=>{S.mode=e.target.value;renderVerdict()};
$('#spikeR').oninput=e=>{S.spike=+e.target.value;$('#spikeOut').textContent=S.spike+'%';renderVerdict()};
$('#extR').oninput=e=>{S.extreme=+e.target.value;$('#extOut').textContent=S.extreme;renderVerdict()};
$('#meanRevT').onchange=e=>{S.meanRev=e.target.checked;renderVerdict()};
$('#guardT').onchange=e=>{S.guard=e.target.checked;renderVerdict()};
$('#tfSel').onchange=e=>{S.tf=e.target.value;lastLivePrice=null;update(true)};
$('#timeR').oninput=e=>{S.simMin=+e.target.value;renderSession();renderVerdict();drawMain()};
$('#styleT').onchange=e=>{S.candles=e.target.checked;drawMain()};
$('#ma20T').onchange=e=>{S.ma20=e.target.checked;drawMain()};
$('#ma200T').onchange=e=>{S.ma200=e.target.checked;drawMain()};
$('#vwapT').onchange=e=>{S.vwap=e.target.checked;drawMain()};
$('#guidesT').onchange=e=>{S.guides=e.target.checked;drawMain()};
$('#liveT').onchange=e=>{S.live=e.target.checked;renderLiveUI();drawMain()};
$('#pauseBtn').onclick=()=>{S.live=!S.live;$('#liveT').checked=S.live;renderLiveUI();drawMain();ping(S.live?660:330)};
$('#spdR').oninput=e=>{S.speed=+e.target.value;$('#spdOut').textContent=S.speed.toFixed(1)+'×'};
$('#tvolR').oninput=e=>{S.tvol=+e.target.value;$('#tvolOut').textContent=S.tvol.toFixed(1)+'×'};
$('#sealBtn').onclick=()=>{sealBar(getLive());tickUI();ping(760);toast('Bar sealed · '+getLive().seals+' this session')};
$('#stepBtn').onclick=()=>{doTick(1);tickUI()};
$('#resetLiveBtn').onclick=()=>{const k=liveKey();const snap=liveStore[k]?JSON.parse(JSON.stringify(liveStore[k])):null;
 delete liveStore[k];lastLivePrice=null;tickUI();
 toast('Live tape reset',function(){if(snap)liveStore[k]=snap;tickUI()})};
$('#stopDn').onclick=()=>{S.stop=clamp(S.stop-5,5,100);renderRisk();renderVerdict()};
$('#stopUp').onclick=()=>{S.stop=clamp(S.stop+5,5,100);renderRisk();renderVerdict()};
$('#stopIn').onchange=e=>{S.stop=clamp(+e.target.value||25,5,100);renderRisk();renderVerdict()};
$('#ctDn').onclick=()=>{S.ct=clamp(S.ct-1,1,5);renderRisk();renderVerdict()};
$('#ctUp').onclick=()=>{S.ct=clamp(S.ct+1,1,5);renderRisk();renderVerdict()};
$('#ctIn').onchange=e=>{S.ct=clamp(+e.target.value||1,1,5);renderRisk();renderVerdict()};
$('#pnlDn').onclick=()=>{S.pnl-=25;renderRisk();renderVerdict()};
$('#pnlUp').onclick=()=>{S.pnl+=25;renderRisk();renderVerdict()};
$('#pnlIn').onchange=e=>{S.pnl=+e.target.value||0;renderRisk();renderVerdict()};
$('#b0').onclick=()=>{S.bullets[0]=!S.bullets[0];renderRisk();renderVerdict();ping(440)};
$('#b1').onclick=()=>{S.bullets[1]=!S.bullets[1];renderRisk();renderVerdict();ping(440)};
$('#soundBtn').onclick=()=>{S.sound=!S.sound;$('#soundBtn').textContent=S.sound?'🔊':'🔇';if(S.sound)ping(660)};
$('#refreshBtn').onclick=()=>{seedSalt++;autoLeft=900;initMacro();lastLivePrice=null;update(true);ping(520);toast('Feed refreshed · '+fmtTime(S.simMin)+' EST')};
$('#resetBtn').onclick=()=>{undoSnap=JSON.parse(JSON.stringify(S));const savedSnap=JSON.parse(JSON.stringify(saved));
 S=Object.assign({},DEF,{bullets:[false,false]});saved={};initMacro();lastLivePrice=null;
 syncInputs();syncScen();update(true);toast('Reset to defaults',function(){S=undoSnap;saved=savedSnap;syncInputs();syncScen();update(true)})};
$('#randBtn').onclick=()=>{const ks=Object.keys(SC);S.scenario=ks[Math.floor(Math.random()*ks.length)];
 S.spike=+(2+Math.random()*8).toFixed(1);S.extreme=Math.round(24+Math.random()*12);
 initMacro();lastLivePrice=null;syncInputs();syncScen();update(true);ping(600);toast('Shuffled: '+SC[S.scenario].label)};
$('#pngBtn').onclick=()=>{download('NQ_'+S.scenario+'_'+S.tf+'.png',$('#nqChart').toDataURL('image/png'));toast('Chart PNG exported')};
$('#jsonBtn').onclick=()=>{const v=verdict();const blob=new Blob([JSON.stringify({settings:S,verdict:{title:v.title,short:v.shortP,long:v.longP},savedHeadlines:Object.keys(saved).filter(k=>saved[k]),scenario:SC[S.scenario]},null,2)],{type:'application/json'});
 download('nq_snapshot.json',URL.createObjectURL(blob));toast('Snapshot JSON exported')};
$$('.tab').forEach(t=>t.onclick=()=>{$$('.tab').forEach(x=>x.classList.toggle('on',x===t));
 ['macro','news','tech','inter'].forEach(k=>$('#tab-'+k).hidden=k!==t.dataset.tab);
 if(t.dataset.tab==='macro')requestAnimationFrame(drawMain)});
$$('.chip[data-f]').forEach(c=>c.onclick=()=>{newsF=c.dataset.f;$$('.chip[data-f]').forEach(x=>x.classList.toggle('on',x===c));renderNews()});
$('#newsSearch').oninput=e=>{newsQ=e.target.value.toLowerCase();renderNews()};
$$('.chip[data-tf]').forEach(c=>c.onclick=()=>{techF=c.dataset.tf;$$('.chip[data-tf]').forEach(x=>x.classList.toggle('on',x===c));renderTech()});
$('#techSearch').oninput=e=>{techQ=e.target.value.toLowerCase();renderTech()};
$('#techSort').onchange=e=>{techSort=e.target.value;renderTech()};
$('#techSrc').onchange=e=>{techSrc=e.target.value;renderTech()};
$('#clearSaved').onclick=()=>{const snap=JSON.parse(JSON.stringify(saved));
 const had=Object.keys(snap).some(k=>snap[k]);
 saved={};renderTech();
 if(had)toast('Saved headlines cleared',function(){saved=snap;renderTech()});else toast('Nothing saved yet')};
$('#techWatch').addEventListener('click',e=>{const w=e.target.closest('[data-wtk]');if(!w)return;
 techTk=techTk===w.dataset.wtk?null:w.dataset.wtk;renderTech();ping(700)});
$('#techList').addEventListener('click',e=>{
 const st=e.target.closest('[data-star]');
 if(st){const id=st.dataset.star;saved[id]=!saved[id];renderTech();ping(saved[id]?880:440);return}
 const tk=e.target.closest('[data-tk]');
 if(tk){techTk=techTk===tk.dataset.tk?null:tk.dataset.tk;renderTech();ping(700)}});
const wrap=$('#chartWrap');
wrap.addEventListener('pointermove',e=>{const r=wrap.getBoundingClientRect();mouse={x:e.clientX-r.left,y:e.clientY-r.top};drawMain()});
wrap.addEventListener('pointerleave',()=>{mouse=null;drawMain()});
function syncInputs(){$('#modeSel').value=S.mode;$('#spikeR').value=S.spike;$('#spikeOut').textContent=S.spike+'%';
 $('#extR').value=S.extreme;$('#extOut').textContent=S.extreme;$('#meanRevT').checked=S.meanRev;$('#guardT').checked=S.guard;
 $('#tfSel').value=S.tf;$('#timeR').value=S.simMin;$('#styleT').checked=S.candles;$('#ma20T').checked=S.ma20;
 $('#ma200T').checked=S.ma200;$('#vwapT').checked=S.vwap;$('#guidesT').checked=S.guides;
 $('#liveT').checked=S.live;$('#spdR').value=S.speed;$('#spdOut').textContent=S.speed.toFixed(1)+'×';
 $('#tvolR').value=S.tvol;$('#tvolOut').textContent=S.tvol.toFixed(1)+'×';
 $('#soundBtn').textContent=S.sound?'🔊':'🔇'}
new ResizeObserver(()=>{drawMain();renderTiles()}).observe(wrap);
let lastT=performance.now();
setInterval(()=>{const now=performance.now();let dt=(now-lastT)/1000;lastT=now;dt=clamp(dt,0,.5);
 if(S.live){doTick(dt*S.speed);tickUI();}
},250);
setInterval(()=>{renderSession();autoLeft--;if(autoLeft<=0){autoLeft=900;seedSalt++;initMacro();lastLivePrice=null;update(true);toast('Auto-refresh (15 min)')}
 $('#autoPill').textContent='auto '+fmtTime(autoLeft)},1000);
initMacro();syncInputs();syncScen();update(true);tickUI();
})();
</script>
</body>
</html>
"""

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
