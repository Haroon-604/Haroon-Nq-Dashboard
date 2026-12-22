# -*- coding: utf-8 -*-
"""
NQ COMMAND · Haroon — Fear Logic Fixed (v2.2)
Streamlit entry point: app.py

The previous build failed because raw HTML was parsed as Python
(SyntaxError: invalid character '·' U+00B7 at the <title> line).
This file is valid Python: the entire interactive dashboard lives
inside a string and is rendered through streamlit.components.v1.html,
so the host runtime executes it cleanly.

Fixes in this pass:
  * Gauge arc geometry corrected to a true top semicircle (sweep flag).
  * Sparkline canvases no longer inherit tile height (fixed 44px).
  * Export actions fall back to window.open when iframe downloads are blocked.
  * Tier ladder added to the verdict so the fixed fear engine is legible at a glance.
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
<title>NQ COMMAND · Haroon — Fear Logic Fixed</title>
<link rel="preconnect" href="https://fonts.googleapis.com">
<link href="https://fonts.googleapis.com/css2?family=Space+Grotesk:wght@400;500;600;700&family=IBM+Plex+Mono:wght@400;500;600&display=swap" rel="stylesheet">
<style>
:root{
  --bg0:#05070d; --bg1:#0a0f1c; --panel:#0e1526; --panel2:#121b30; --line:#1d2a44; --line2:#27395c;
  --ink:#e9edf6; --mut:#8fa0bd; --dim:#5b6b8c;
  --bull:#3ddc84; --bear:#ff5470; --amber:#ffb020; --orange:#ff8a3d; --cyan:#39c6ff; --mag:#e455f7; --lime:#b8f04a; --gold:#f5d76e
