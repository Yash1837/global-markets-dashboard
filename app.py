"""
Global Markets Terminal
=======================
An institutional-style, multi-currency market analytics web app built with
Streamlit, yfinance, pandas, numpy and plotly. 100% free data sources.

Run locally:   streamlit run app.py
"""

from __future__ import annotations

import html as html_lib
import json
import math
import time
from datetime import date, datetime, timedelta, timezone

import numpy as np
import pandas as pd
import plotly.graph_objects as go
import streamlit as st
import streamlit.components.v1 as components
from plotly.subplots import make_subplots

from utils import market_data as md
from utils import news_fetcher as nf
try:
    from utils import report as rp  # needs fpdf2 (pip install -r requirements.txt)
except ImportError:
    rp = None


# --------------------------------------------------------------------------- #
# Page setup & theme
# --------------------------------------------------------------------------- #
st.set_page_config(
    page_title="Global Markets Terminal",
    page_icon="📈",
    layout="wide",
    initial_sidebar_state="auto",
)

BG, CARD, BORDER = "#0B1120", "#1E293B", "#334155"
GREEN, RED, AMBER, BLUE, VIOLET = "#10B981", "#EF4444", "#F59E0B", "#38BDF8", "#A78BFA"
TEXT, MUTED = "#E2E8F0", "#94A3B8"
SERIES_COLORS = [BLUE, AMBER, VIOLET, "#F472B6", GREEN, "#FB923C"]

st.markdown(
    """
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@400;500;600;700;800&family=JetBrains+Mono:wght@500;700&display=swap');
html, body, [class*="css"], .stApp { font-family: 'Inter', sans-serif; }
.stApp { background: radial-gradient(1200px 600px at 10% -10%, rgba(16,185,129,0.10), transparent 60%),
                     radial-gradient(900px 500px at 110% 0%, rgba(56,189,248,0.10), transparent 60%), #0B1120; }
#MainMenu, footer { visibility: hidden; }
.block-container { padding-top: 1.2rem; padding-bottom: 3rem; max-width: 1500px; }
section[data-testid="stSidebar"] { background: #0F172A; border-right: 1px solid #1E293B; }

/* ---------- Hero ---------- */
.hero { display:flex; justify-content:space-between; align-items:flex-end; flex-wrap:wrap; gap:12px; margin-bottom:6px; }
.hero h1 { font-size: clamp(1.6rem, 3.2vw, 2.6rem); font-weight:800; margin:0; letter-spacing:-0.02em;
           background: linear-gradient(90deg, #10B981, #38BDF8 45%, #A78BFA); -webkit-background-clip:text;
           background-clip:text; color:transparent; }
.hero .sub { color:#94A3B8; font-size:0.95rem; margin-top:2px; }
.live-pill { display:inline-flex; align-items:center; gap:8px; padding:6px 12px; border-radius:999px;
             background:rgba(16,185,129,0.10); border:1px solid rgba(16,185,129,0.35); color:#A7F3D0;
             font-size:0.8rem; font-weight:600; }
.dot { width:8px; height:8px; border-radius:50%; background:#10B981; display:inline-block;
       box-shadow:0 0 0 0 rgba(16,185,129,0.7); animation: pulse 1.8s infinite; }
.dot.off { background:#64748B; animation:none; box-shadow:none; }
@keyframes pulse { 0% {box-shadow:0 0 0 0 rgba(16,185,129,0.6);} 70% {box-shadow:0 0 0 10px rgba(16,185,129,0);} 100% {box-shadow:0 0 0 0 rgba(16,185,129,0);} }

/* ---------- Ticker tape ---------- */
.tape { overflow:hidden; white-space:nowrap; border-top:1px solid #1E293B; border-bottom:1px solid #1E293B;
        background:linear-gradient(90deg, #0B1120, #111827 20%, #111827 80%, #0B1120); padding:9px 0; margin:10px 0 16px 0;
        mask-image: linear-gradient(90deg, transparent, #000 6%, #000 94%, transparent); }
.tape-inner { display:inline-block; animation: scroll 70s linear infinite; }
.tape:hover .tape-inner { animation-play-state: paused; }
.tape-item { display:inline-block; margin:0 26px; font-family:'JetBrains Mono', monospace; font-size:0.86rem; color:#CBD5E1; }
.tape-item b { color:#F8FAFC; margin-right:6px; }
@keyframes scroll { from { transform: translateX(0); } to { transform: translateX(-50%); } }

/* ---------- Cards ---------- */
.grid { display:grid; grid-template-columns: repeat(auto-fill, minmax(190px, 1fr)); gap:12px; margin:6px 0 14px 0; }
.card { background:linear-gradient(160deg, #1E293B, #172033); border:1px solid #273449; border-radius:14px; padding:14px 14px 10px 14px;
        position:relative; overflow:hidden; animation: rise .6s ease both; transition: transform .2s ease, border-color .2s ease; }
.card:hover { transform: translateY(-3px); border-color:#3B4B66; }
.card.click { cursor:pointer; }
.card.click:hover { border-color:#38BDF8; box-shadow: 0 6px 22px rgba(56,189,248,0.18); }
.card.click:focus-visible { outline:2px solid #38BDF8; outline-offset:2px; }
.card .go { font-size:0.68rem; color:#38BDF8; opacity:0; transition:opacity .2s; }
.card.click:hover .go { opacity:1; }
.card.up { box-shadow: inset 3px 0 0 #10B981; }
.card.down { box-shadow: inset 3px 0 0 #EF4444; }
.card .nm { font-size:0.78rem; color:#94A3B8; font-weight:600; text-transform:uppercase; letter-spacing:.05em; }
.card .px { font-family:'JetBrains Mono', monospace; font-size:1.25rem; font-weight:700; color:#F8FAFC; margin-top:4px; }
.card .row { display:flex; justify-content:space-between; align-items:center; margin-top:4px; }
/* Profile */
.prof { display:flex; align-items:center; gap:16px; flex-wrap:wrap; background:linear-gradient(120deg,#13203A,#1A1F3A 60%,#1E293B);
        border:1px solid #273449; border-radius:16px; padding:16px 18px; margin:4px 0 12px 0; }
.avatar { width:54px; height:54px; border-radius:50%; display:flex; align-items:center; justify-content:center; flex:none;
          background:linear-gradient(135deg,#10B981,#38BDF8); color:#0B1120; font-weight:800; font-size:1.2rem; }
.avatar.sm { width:36px; height:36px; font-size:0.85rem; }
.pname { font-weight:800; font-size:1.25rem; color:#F8FAFC; } .pname.sm { font-size:0.95rem; }
.psub { color:#94A3B8; font-size:0.78rem; }
.pstats { display:flex; gap:22px; margin-left:auto; }
.pstats div { display:flex; flex-direction:column; align-items:center; }
.pstats b { font-family:'JetBrains Mono',monospace; font-size:1.2rem; color:#F8FAFC; }
.pstats span { color:#94A3B8; font-size:0.72rem; text-transform:uppercase; letter-spacing:.05em; }
.pchip { display:flex; align-items:center; gap:10px; padding:10px 12px; border-radius:14px; cursor:pointer;
         background:linear-gradient(120deg,#13203A,#1E293B); border:1px solid #273449; transition:border-color .2s; }
.pchip:hover { border-color:#38BDF8; } .pchip .go-arrow { margin-left:auto; color:#38BDF8; font-size:1.3rem; }
/* Side watchlist */
.wrow { display:grid; grid-template-columns: 1fr auto; grid-template-rows:auto auto; column-gap:8px; padding:7px 8px;
        border-radius:10px; cursor:pointer; border:1px solid transparent; transition:background .15s, border-color .15s; }
.wrow:hover { background:#1E293B; border-color:#334155; }
.wrow .wn { font-size:0.82rem; font-weight:600; color:#E2E8F0; white-space:nowrap; overflow:hidden; text-overflow:ellipsis; }
.wrow .wp { font-family:'JetBrains Mono',monospace; font-size:0.8rem; color:#F8FAFC; text-align:right; }
.wrow .wc { grid-column:2; font-family:'JetBrains Mono',monospace; font-size:0.72rem; text-align:right; }
/* Multi-chart headers */
.mhead { display:flex; justify-content:space-between; align-items:baseline; gap:8px; padding:8px 10px; margin-top:6px;
         border-radius:10px 10px 0 0; background:#172033; border:1px solid #273449; border-bottom:none; cursor:pointer; }
.mhead:hover { border-color:#38BDF8; }
.mhead .mn { font-weight:700; font-size:0.88rem; color:#F8FAFC; }
.mhead .mp { font-family:'JetBrains Mono',monospace; font-size:0.8rem; color:#CBD5E1; }
.chg { font-family:'JetBrains Mono', monospace; font-size:0.8rem; font-weight:700; padding:2px 8px; border-radius:8px; }
.chg.up { color:#10B981; background:rgba(16,185,129,0.12); }
.chg.down { color:#EF4444; background:rgba(239,68,68,0.12); }
.badge { font-size:0.72rem; font-weight:700; padding:2px 8px; border-radius:999px; border:1px solid; }
@keyframes rise { from { opacity:0; transform: translateY(10px);} to { opacity:1; transform: translateY(0);} }
.spark path.line { stroke-dasharray: 100; stroke-dashoffset: 100; animation: draw 1.4s ease forwards; }
@keyframes draw { to { stroke-dashoffset: 0; } }

/* ---------- Section titles & chips ---------- */
.sec { font-size:1.05rem; font-weight:700; color:#F1F5F9; margin:18px 0 6px 0; display:flex; align-items:center; gap:8px; }
.sec small { color:#64748B; font-weight:500; font-size:0.8rem; }
.chips { display:flex; flex-wrap:wrap; gap:8px; margin:4px 0 8px 0; }
.chip { display:inline-flex; align-items:center; gap:7px; padding:5px 11px; border-radius:999px; background:#111827;
        border:1px solid #1F2A3C; font-size:0.78rem; color:#CBD5E1; }
.kpi { background:#111827; border:1px solid #1F2A3C; border-radius:12px; padding:12px 14px; animation: rise .6s ease both; }
.kpi .l { color:#94A3B8; font-size:0.75rem; text-transform:uppercase; letter-spacing:.06em; font-weight:600; }
.kpi .v { color:#F8FAFC; font-size:1.35rem; font-weight:800; font-family:'JetBrains Mono', monospace; margin-top:2px; }
.kpi .s { color:#64748B; font-size:0.78rem; }

/* ---------- Comparison matrix ---------- */
.mx-wrap { overflow-x:auto; border-radius:14px; border:1px solid #273449; }
table.mx { width:100%; border-collapse:collapse; font-size:0.88rem; min-width:560px; }
table.mx th, table.mx td { padding:10px 12px; border-bottom:1px solid #1F2A3C; text-align:right; }
table.mx th { background:#111827; color:#E2E8F0; font-weight:700; position:sticky; top:0; }
table.mx td:first-child, table.mx th:first-child { text-align:left; color:#94A3B8; font-weight:600; background:#0F172A; position:sticky; left:0; }
table.mx td { font-family:'JetBrains Mono', monospace; color:#E2E8F0; background:#162033; }
table.mx tr:hover td { background:#1B2840; }
.lead { color:#FCD34D; font-size:0.75rem; margin-left:4px; }

/* ---------- News ---------- */
.news { background:#111827; border:1px solid #1F2A3C; border-radius:12px; padding:12px 14px; margin-bottom:10px; animation: rise .5s ease both; }
.news a { color:#F1F5F9; text-decoration:none; font-weight:600; font-size:0.98rem; }
.news a:hover { color:#38BDF8; }
.news .meta { margin-top:6px; display:flex; gap:10px; align-items:center; font-size:0.78rem; color:#94A3B8; }
.pub { font-weight:700; font-size:0.72rem; padding:2px 8px; border-radius:6px; background:rgba(255,255,255,0.06); border:1px solid; }

/* ---------- Case study ---------- */
.callout { background:linear-gradient(135deg, rgba(16,185,129,0.10), rgba(56,189,248,0.06)); border:1px solid rgba(16,185,129,0.30);
           border-radius:14px; padding:16px 18px; color:#D1FAE5; line-height:1.6; }
.disclaimer { margin-top:34px; padding:14px 16px; border-radius:12px; background:#111827; border:1px solid #1F2A3C;
              color:#94A3B8; font-size:0.8rem; line-height:1.55; }
div[data-testid="stMetricValue"] > div { font-size: clamp(1.05rem, 1.6vw, 1.5rem); font-family:'JetBrains Mono', monospace; font-weight:700; }
div[data-testid="stMetric"] { background:#111827; border:1px solid #1F2A3C; border-radius:12px; padding:10px 14px; }
.stTabs [data-baseweb="tab-list"] { gap:4px; flex-wrap:wrap; }
.stTabs [data-baseweb="tab"] { background:#111827; border-radius:10px 10px 0 0; padding:8px 14px; }
.stTabs [aria-selected="true"] { background:#1E293B; }
@media (max-width: 640px) { .card .px { font-size:1.05rem; } .grid { grid-template-columns: repeat(2, 1fr); gap:8px; } }
</style>
""",
    unsafe_allow_html=True,
)

# --------------------------------------------------------------------------- #
# Session state
# --------------------------------------------------------------------------- #
if "custom_assets" not in st.session_state:
    st.session_state.custom_assets = {}
for _k, _v in (("portfolio", []), ("watchlist", []), ("profile", {}), ("store_loaded", False), ("alerts_shown", set())):
    if _k not in st.session_state:
        st.session_state[_k] = _v
# Widgets on tabs that are not open are not drawn (that keeps the site fast), and Streamlit forgets the value of a
# widget that is not drawn. Re-saving these keys keeps the visitor's choices when they switch tabs.
for _k in ("dd_pick", "cmp_sel", "news_co", "news_mode", "news_year", "research_tab", "profile_tab", "cs_pick",
           "mc_sel", "mc_cols"):
    if _k in st.session_state:
        st.session_state[_k] = st.session_state[_k]
st.session_state.last_full_run = time.time()


# --------------------------------------------------------------------------- #
# Small helpers
# --------------------------------------------------------------------------- #
def style_fig(fig: go.Figure, height: int = 420, legend: bool = True) -> go.Figure:
    """Consistent dark terminal look for every Plotly chart."""
    fig.update_layout(
        template="plotly_dark",
        paper_bgcolor="rgba(0,0,0,0)",
        plot_bgcolor="rgba(15,23,42,0.6)",
        height=height,
        margin=dict(l=10, r=10, t=48, b=10),
        font=dict(family="Inter, sans-serif", color=TEXT, size=12),
        hovermode="x unified",
        showlegend=legend,
        legend=dict(orientation="h", yanchor="top", y=-0.12, xanchor="left", x=0, bgcolor="rgba(0,0,0,0)"),
        hoverlabel=dict(bgcolor="#0F172A", bordercolor=BORDER, font=dict(family="JetBrains Mono, monospace")),
    )
    fig.update_xaxes(gridcolor="#1E293B", zeroline=False, showspikes=True, spikecolor="#475569", spikethickness=1)
    fig.update_yaxes(gridcolor="#1E293B", zeroline=False)
    return fig


def show_chart(fig: go.Figure, key: str) -> None:
    st.plotly_chart(fig, width="stretch", config={"displaylogo": False, "scrollZoom": False}, key=key)


def sparkline_svg(series: pd.Series, color: str, uid: str) -> str:
    """Tiny animated SVG sparkline (no JavaScript needed)."""
    s = series.dropna()
    if len(s) < 2:
        return ""
    s = s.iloc[:: max(1, len(s) // 60)]
    w, h = 120.0, 34.0
    lo, hi = float(s.min()), float(s.max())
    rng = hi - lo or 1.0
    pts = [(i * w / (len(s) - 1), h - (v - lo) / rng * (h - 4) - 2) for i, v in enumerate(s.values)]
    line = "M" + " L".join(f"{x:.1f},{y:.1f}" for x, y in pts)
    area = line + f" L{w:.1f},{h:.1f} L0,{h:.1f} Z"
    return (
        f'<svg class="spark" viewBox="0 0 {w:.0f} {h:.0f}" preserveAspectRatio="none" width="100%" height="34">'
        f'<defs><linearGradient id="g{uid}" x1="0" y1="0" x2="0" y2="1">'
        f'<stop offset="0%" stop-color="{color}" stop-opacity="0.35"/><stop offset="100%" stop-color="{color}" stop-opacity="0"/>'
        f"</linearGradient></defs>"
        f'<path d="{area}" fill="url(#g{uid})" stroke="none"/>'
        f'<path class="line" d="{line}" pathLength="100" fill="none" stroke="{color}" stroke-width="1.8" '
        f'stroke-linejoin="round" stroke-linecap="round"/></svg>'
    )


def score_badge(score: float) -> str:
    c = md.score_color(score)
    txt = "—" if score is None or math.isnan(score) else f"{score:.0f}"
    return f'<span class="badge" style="color:{c};border-color:{c}55;background:{c}14">Score {txt}</span>'


def kpi(label: str, value: str, sub: str = "", delay: float = 0.0) -> str:
    return (f'<div class="kpi" style="animation-delay:{delay:.2f}s"><div class="l">{label}</div>'
            f'<div class="v">{value}</div><div class="s">{sub}</div></div>')


def color_pct(v: float) -> str:
    if v is None or math.isnan(v):
        return '<span style="color:#64748B">N/A</span>'
    c = GREEN if v >= 0 else RED
    return f'<span style="color:{c}">{v*100:+.2f}%</span>'


def kite_api_key() -> str:
    """Read the Zerodha key from .streamlit/secrets.toml (or Streamlit Cloud secrets)."""
    try:
        key = str(st.secrets.get("KITE_API_KEY", "")).strip()
    except Exception:
        key = ""
    if not key or key.startswith("your_"):
        return ""
    return key


@st.cache_data(ttl=300, show_spinner=False)
def _load_asset_cached(ticker: str, native: str, display: str, period: str) -> dict:
    df = md.get_converted(ticker, native, display)
    if df.empty:
        raise ValueError(f"no data for {ticker}")  # not cached, so it is retried on the next run
    return {"ok": True, "df": df, "stats": md.compute_stats(df, period), "score": md.health_score(df, period)}


def load_asset(ticker: str, native: str, display: str, period: str) -> dict:
    """Converted history + stats + health score for one asset (cached 5 min when it succeeds)."""
    try:
        return _load_asset_cached(ticker, native, display, period)
    except Exception:
        return {"ok": False}


# --------------------------------------------------------------------------- #
# Sidebar: global controls
# --------------------------------------------------------------------------- #
PROFILE_BOX = st.sidebar.container()   # filled further down, once prices are loaded
WATCH_BOX = st.sidebar.container()

with st.sidebar:
    st.markdown("---")
    st.markdown("### 🌐 Control Panel")
    disp = st.selectbox(
        "Display Currency",
        list(md.CURRENCIES.keys()),
        index=0,
        format_func=lambda c: md.CURRENCIES[c][0],
        help="Every price, market value and chart is converted into this currency using daily FX rates.",
    )
    period = st.select_slider("Lookback Period", options=list(md.PERIODS.keys()), value="1Y")

    st.markdown("---")
    st.markdown("**➕ Add any Yahoo Finance ticker**")
    with st.form("custom_ticker", clear_on_submit=True):
        c_tk = st.text_input("Ticker", placeholder="e.g. INFY.NS, MSFT, 7203.T").strip().upper()
        c_nm = st.text_input("Display name (optional)", placeholder="e.g. Infosys")
        c_ccy = st.selectbox("Native currency", md.NATIVE_CURRENCIES, index=0)
        c_typ = st.radio("Type", ["Equity", "Index"], horizontal=True)
        added = st.form_submit_button("Add to dashboard", width="stretch")
    if added and c_tk:
        test = md.fetch_history(c_tk, "5y")
        if test.empty:
            st.error(f"Couldn't find data for **{c_tk}** on Yahoo Finance. Check the symbol and try again.")
        else:
            name = (c_nm or c_tk).strip()
            meta = {"ticker": c_tk, "currency": c_ccy, "type": c_typ, "flag": "⭐", "news": name}
            st.session_state.custom_assets[name] = meta
            st.success(f"Added **{name}** ({c_tk}). It now appears in every selector.")
    if st.session_state.custom_assets:
        st.caption("Your custom assets: " + ", ".join(st.session_state.custom_assets.keys()))
        if st.button("Clear custom assets", width="stretch"):
            st.session_state.custom_assets = {}
            st.rerun()

    st.markdown("---")
    auto = st.toggle("Auto-refresh every 5 min", value=False,
                     help="Re-pulls prices every 5 minutes while this tab is open (Yahoo data is ~15 min delayed).")
    if st.button("🔄 Refresh data now", width="stretch"):
        st.cache_data.clear()
        st.rerun()
    st.caption("Data: Yahoo Finance (delayed) · News: Google News RSS. Free sources, no API keys.")

ASSETS = md.all_assets(st.session_state.custom_assets)
SYM = md.currency_symbol(disp)

if auto:
    @st.fragment(run_every=60)
    def _auto_refresh() -> None:
        # Triggers a full rerun once the 5-minute cache window has passed.
        if time.time() - st.session_state.get("last_full_run", 0) >= 295:
            st.rerun(scope="app")

    _auto_refresh()

# --------------------------------------------------------------------------- #
# Load data for the whole universe once (cached)
# --------------------------------------------------------------------------- #
def _load_all(assets: dict, display: str, lookback: str) -> dict:
    """Load every asset. One at a time on purpose: yfinance shares one web session, and parallel calls made Yahoo
    drop data. Results are cached for 5 minutes, so only the first visitor in a while waits."""
    return {n: load_asset(m["ticker"], m["currency"], display, lookback) for n, m in assets.items()}


with st.spinner("Pulling global market data…"):
    DATA = _load_all(ASSETS, disp, period)

available = [n for n in ASSETS if DATA[n]["ok"]]
sessions = md.market_sessions()
n_open = sum(s["open"] for s in sessions)

# --------------------------------------------------------------------------- #
# Hero + ticker tape
# --------------------------------------------------------------------------- #
now_ist = datetime.now(timezone.utc) + timedelta(hours=5, minutes=30)
pill = (f'<span class="live-pill"><span class="dot{"" if n_open else " off"}"></span>'
        f'{n_open} of {len(sessions)} major exchanges open · {now_ist:%d %b %Y, %H:%M} IST</span>')
st.markdown(
    f'<div class="hero"><div><h1>Global Markets Terminal</h1>'
    f'<div class="sub">Multi-currency analytics across 8 world indices & leading equities · '
    f"all values in <b style='color:#E2E8F0'>{md.CURRENCIES[disp][0]}</b> · lookback <b style='color:#E2E8F0'>{period}</b></div></div>"
    f"<div>{pill}</div></div>",
    unsafe_allow_html=True,
)

if available:
    items = []
    for n in available:
        stt = DATA[n]["stats"]
        up = stt["chg_1d"] >= 0
        c = GREEN if up else RED
        arrow = "▲" if up else "▼"
        items.append(f'<span class="tape-item"><b>{md.flag_img(ASSETS[n]["flag"], 12)}{n}</b>{md.fmt_price(stt["price"], disp)} '
                     f'<span style="color:{c}">{arrow} {stt["chg_1d"]*100:+.2f}%</span></span>')
    tape = "".join(items)
    st.markdown(f'<div class="tape"><div class="tape-inner">{tape}{tape}</div></div>', unsafe_allow_html=True)
else:
    st.error("⚠️ Market data is temporarily unavailable from Yahoo Finance. Please press **Refresh data now** "
             "in the sidebar in a minute. The Titan case study and methodology tabs still work.")

TAB_LABELS = ["🌍 Market Pulse", "🔬 Asset Deep-Dive", "⚔️ Compare", "📺 Multi-Chart", "📚 Research",
              "👤 Profile", "📐 Methodology"]
T_PULSE, T_DD, T_CMP, T_MULTI, T_RESEARCH, T_PROFILE, T_METHOD = range(len(TAB_LABELS))
RESEARCH_LABELS = ["🏢 Company Case Studies", "📰 News Timeline"]
PROFILE_LABELS = ["💼 My Holdings", "🔔 My Alerts", "⚙️ My Data"]
try:  # Streamlit >= 1.55: tabs remember which one is open, so clicks can switch tabs
    tabs = st.tabs(TAB_LABELS, key="main_tab", on_change="rerun")
    CAN_SWITCH_TABS = True
except TypeError:  # older Streamlit: everything still works, cards just can't switch tabs for you
    tabs = st.tabs(TAB_LABELS)
    CAN_SWITCH_TABS = False
ACTIVE_TAB = st.session_state.get("main_tab") or TAB_LABELS[0]


def is_open(i: int) -> bool:
    """Only the open tab is computed, so the site doesn't fetch news/fundamentals nobody is looking at."""
    return (not CAN_SWITCH_TABS) or ACTIVE_TAB == TAB_LABELS[i]


def make_subtabs(labels: list[str], key: str):
    """Tabs inside a tab. Returns (containers, index of the open one)."""
    if CAN_SWITCH_TABS:
        boxes = st.tabs(labels, key=key, on_change="rerun")
        cur = st.session_state.get(key) or labels[0]
        return boxes, labels.index(cur) if cur in labels else 0
    return st.tabs(labels), None


def sub_open(sub, i: int) -> bool:
    return sub is not None and (sub[1] is None or sub[1] == i)


def go_to_tab(i: int) -> None:
    if CAN_SWITCH_TABS:
        st.session_state.main_tab = TAB_LABELS[i]


def open_in_deep_dive(name: str) -> None:
    """Pick this asset in Asset Deep-Dive and jump to that tab (used from callbacks only)."""
    st.session_state.dd_pick = name
    if CAN_SWITCH_TABS:
        st.session_state.main_tab = TAB_LABELS[1]


# --------------------------------------------------------------------------- #
# Tiny in-page components (no extra packages): clickable cards + browser storage
# --------------------------------------------------------------------------- #
_CARDS_JS = """
export default function(component) {
  const { data, setTriggerValue, parentElement } = component;
  let box = parentElement.querySelector(':scope > .gmt-cards');
  if (!box) { box = document.createElement('div'); box.className = 'gmt-cards'; parentElement.appendChild(box); }
  if (box.dataset.html !== data) { box.innerHTML = data; box.dataset.html = data; }
  const go = (el) => {
    setTriggerValue('clicked', el.getAttribute('data-name'));
    const main = document.querySelector('[data-testid="stMain"]');
    if (main) { main.scrollTo({ top: 0, behavior: 'smooth' }); }
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };
  box.querySelectorAll('[data-name]').forEach((el) => {
    el.onclick = () => go(el);
    el.onkeydown = (e) => { if (e.key === 'Enter' || e.key === ' ') { e.preventDefault(); go(el); } };
  });
}
"""

_STORE_JS = """
export default function(component) {
  const { data, setStateValue } = component;
  const KEY = 'gmt_store_v1';
  let stored = '{}';
  try {
    if (data && typeof data.save === 'string') { window.localStorage.setItem(KEY, data.save); }
    stored = window.localStorage.getItem(KEY) || '{}';
  } catch (e) { stored = '{}'; }
  setStateValue('stored', stored);
}
"""

HAS_V2 = hasattr(st, "components") and hasattr(st.components, "v2")
if HAS_V2:
    _cards_component = st.components.v2.component("gmt_cards", js=_CARDS_JS, isolate_styles=False)
    _store_component = st.components.v2.component("gmt_store", js=_STORE_JS)


def clickable_cards(cards_html: str, key: str) -> None:
    """Render a grid of cards; clicking a card opens it in Asset Deep-Dive."""
    if not HAS_V2:
        st.markdown(cards_html, unsafe_allow_html=True)
        return

    def _on_click() -> None:
        state = st.session_state.get(key) or {}
        name = state.get("clicked") if hasattr(state, "get") else getattr(state, "clicked", None)
        if isinstance(name, str) and name.startswith("tab:"):
            go_to_tab(int(name[4:]))
        elif name and name in ASSETS:
            open_in_deep_dive(name)

    _cards_component(key=key, data=cards_html, on_clicked_change=_on_click)


def browser_store() -> None:
    """Load the visitor's portfolio + watchlist from their browser once, and save them back after every change."""
    if not HAS_V2:
        return
    payload = None
    if st.session_state.store_loaded:
        payload = json.dumps({"portfolio": st.session_state.portfolio, "watchlist": st.session_state.watchlist,
                              "profile": st.session_state.profile})
    res = _store_component(key="gmt_store", data={"save": payload}, height=0, on_stored_change=lambda: None)
    raw = res.get("stored") if hasattr(res, "get") else getattr(res, "stored", None)
    if raw is not None and not st.session_state.store_loaded:
        try:
            saved = json.loads(raw) or {}
        except (TypeError, ValueError):
            saved = {}
        pf, wl = saved.get("portfolio"), saved.get("watchlist")
        if isinstance(pf, list) and not st.session_state.portfolio:
            st.session_state.portfolio = [h for h in pf if isinstance(h, dict)]
        if isinstance(wl, list) and not st.session_state.watchlist:
            st.session_state.watchlist = [w for w in wl if isinstance(w, dict)]
        if isinstance(saved.get("profile"), dict) and not st.session_state.profile:
            st.session_state.profile = saved["profile"]
        st.session_state.store_loaded = True
        st.rerun()


# --------------------------------------------------------------------------- #
# Feature F: Quick-Invest launcher (shared by Deep-Dive and Compare)
# --------------------------------------------------------------------------- #
def render_launcher(name: str, key: str) -> None:
    meta = ASSETS[name]
    tk = meta["ticker"]
    is_indian = tk.endswith(".NS") or tk.endswith(".BO")
    st.markdown(f"**⚡ Quick-Invest (CNC) · {name}**")
    if meta["type"] == "Index":
        st.caption("Indices can't be bought directly; consider an index fund or ETF tracking it via your broker.")
        return
    if not is_indian:
        st.caption("Groww / Zerodha launch links are for NSE/BSE-listed shares. This stock trades abroad; Indian "
                   "investors can buy it through the international (US stocks) section of their broker.")
        return

    symbol = tk.rsplit(".", 1)[0]
    exchange = "NSE" if tk.endswith(".NS") else "BSE"
    qty = st.number_input("Quantity (shares)", min_value=1, max_value=100000, value=1, step=1, key=f"qty_{key}")
    inr = load_asset(tk, "INR", "INR", period)
    if inr["ok"]:
        est = inr["stats"]["price"] * qty
        st.caption(f"Indicative value at last close: **₹{est:,.2f}** (live price on the broker may differ).")

    slug = meta.get("groww")
    groww_url = f"https://groww.in/stocks/{slug}" if slug else f"https://groww.in/search?q={symbol}"
    st.link_button("Open on Groww ↗", groww_url, width="stretch")

    api_key = kite_api_key()
    if not api_key:
        st.caption("Zerodha Kite button: add your `KITE_API_KEY` in `.streamlit/secrets.toml` "
                   "(or the app's Secrets on Streamlit Cloud) to enable it.")
        return
    basket = json.dumps([{
        "variety": "regular", "tradingsymbol": symbol, "exchange": exchange,
        "transaction_type": "BUY", "order_type": "MARKET", "quantity": int(qty), "product": "CNC",
    }])
    basket_attr = html_lib.escape(basket, quote=True)
    key_attr = html_lib.escape(api_key, quote=True)
    sym_txt = html_lib.escape(symbol)
    form = f"""
    <form method="post" action="https://kite.zerodha.com/connect/basket" target="_blank" style="margin:0">
      <input type="hidden" name="api_key" value="{key_attr}"/>
      <input type="hidden" name="data" value="{basket_attr}"/>
      <button type="submit" style="width:100%;padding:10px;border-radius:8px;border:1px solid #F97316;
        background:linear-gradient(90deg,#F97316,#EA580C);color:white;font-weight:700;font-family:Inter,sans-serif;
        cursor:pointer;font-size:14px">Buy {qty} × {sym_txt} on Zerodha Kite (CNC) ↗</button>
    </form>
    <div style="color:#94A3B8;font-size:11px;font-family:Inter,sans-serif;margin-top:6px">
      Opens Zerodha in a new tab. You log in and confirm the order there; nothing is placed from this site.
    </div>"""
    if hasattr(st, "iframe"):  # Streamlit >= 1.52
        st.iframe(form, height=80)
    else:
        components.html(form, height=80)


# =========================================================================== #
# TAB 1 — Market Pulse (Feature A overview)
# =========================================================================== #
with tabs[T_PULSE]:
    if is_open(T_PULSE):
        chips = "".join(
            f'<span class="chip"><span class="dot{"" if s["open"] else " off"}"></span>{s["name"]} · '
            f'{"OPEN" if s["open"] else "closed"} · {s["local"]} {s["tz"]}</span>' for s in sessions)
        st.markdown(f'<div class="chips">{chips}</div>', unsafe_allow_html=True)
        st.caption("Session status uses regular weekday trading hours; exchange holidays are not modelled.")

        idx_names = [n for n in available if ASSETS[n]["type"] == "Index"]
        eq_names = [n for n in available if ASSETS[n]["type"] == "Equity"]

        if available:
            # ---------- Mood gauge + breadth ----------
            idx_scores = [DATA[n]["score"]["score"] for n in idx_names if not math.isnan(DATA[n]["score"]["score"])]
            mood = float(np.mean(idx_scores)) if idx_scores else float("nan")
            ups = sum(DATA[n]["stats"]["chg_1d"] >= 0 for n in available)
            best = max(available, key=lambda n: DATA[n]["stats"]["chg_period"])
            worst = min(available, key=lambda n: DATA[n]["stats"]["chg_period"])

            g1, g2 = st.columns([1, 2])
            with g1:
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=0 if math.isnan(mood) else mood,
                    number={"suffix": " / 100", "font": {"size": 30, "family": "JetBrains Mono", "color": md.score_color(mood)}},
                    title={"text": "Global Market Health (avg. index score)", "font": {"size": 13, "color": MUTED}},
                    gauge={
                        "axis": {"range": [0, 100], "tickcolor": "#475569"},
                        "bar": {"color": md.score_color(mood), "thickness": 0.28},
                        "bgcolor": "#0F172A", "borderwidth": 0,
                        "steps": [{"range": [0, 50], "color": "rgba(239,68,68,0.18)"},
                                  {"range": [50, 75], "color": "rgba(245,158,11,0.18)"},
                                  {"range": [75, 100], "color": "rgba(16,185,129,0.18)"}],
                    },
                ))
                show_chart(style_fig(gauge, height=250, legend=False), "mood")
            with g2:
                k = st.columns(3)
                k[0].markdown(kpi("Advancers today", f"{ups} / {len(available)}",
                                  f"{len(available)-ups} decliners", 0.0), unsafe_allow_html=True)
                k[1].markdown(kpi(f"Top {period} performer", f"{DATA[best]['stats']['chg_period']*100:+.1f}%",
                                  f"{md.flag_img(ASSETS[best]['flag'], 12)}{best}", 0.1), unsafe_allow_html=True)
                k[2].markdown(kpi(f"Weakest {period}", f"{DATA[worst]['stats']['chg_period']*100:+.1f}%",
                                  f"{md.flag_img(ASSETS[worst]['flag'], 12)}{worst}", 0.2), unsafe_allow_html=True)
                # Period-return leaderboard
                lb = pd.DataFrame({"Asset": available,
                                   "Return": [DATA[n]["stats"]["chg_period"] * 100 for n in available]}).sort_values("Return")
                bar = go.Figure(go.Bar(
                    x=lb["Return"], y=lb["Asset"], orientation="h",
                    marker_color=[GREEN if v >= 0 else RED for v in lb["Return"]],
                    text=[f"{v:+.1f}%" for v in lb["Return"]], textposition="outside", cliponaxis=False,
                    hovertemplate="%{y}: %{x:+.2f}%<extra></extra>",
                ))
                lo_, hi_ = min(0.0, lb["Return"].min()), max(0.0, lb["Return"].max())
                pad_ = (hi_ - lo_) * 0.18 or 1.0
                bar.update_xaxes(range=[lo_ - (pad_ if lo_ < 0 else 0), hi_ + pad_], ticksuffix="%")
                bar.update_layout(title=dict(text=f"{period} return leaderboard in {disp}", font=dict(size=13, color=MUTED)))
                show_chart(style_fig(bar, height=max(260, 22 * len(lb) + 60), legend=False).update_layout(hovermode="closest"),
                           "leader")

            def card_grid(names: list[str], prefix: str) -> None:
                cards = []
                for i, n in enumerate(names):
                    stt, sc = DATA[n]["stats"], DATA[n]["score"]["score"]
                    up = stt["chg_1d"] >= 0
                    spark = sparkline_svg(md.slice_period(DATA[n]["df"], period)["Close"],
                                          GREEN if stt["chg_period"] >= 0 else RED, f"{prefix}{i}")
                    cards.append(
                        f'<div class="card click {"up" if up else "down"}" data-name="{html_lib.escape(n, quote=True)}" '
                        f'role="button" tabindex="0" title="Open {html_lib.escape(n, quote=True)} in Asset Deep-Dive" '
                        f'style="animation-delay:{i*0.05:.2f}s">'
                        f'<div class="nm">{md.flag_img(ASSETS[n]["flag"])}{html_lib.escape(n)}</div>'
                        f'<div class="px">{md.fmt_price(stt["price"], disp)}</div>'
                        f'<div class="row"><span class="chg {"up" if up else "down"}">{"▲" if up else "▼"} {stt["chg_1d"]*100:+.2f}%</span>'
                        f'{score_badge(sc)}</div>{spark}'
                        f'<div class="row" style="font-size:0.72rem;color:#64748B"><span>{period} {stt["chg_period"]*100:+.1f}%</span>'
                        f'<span class="go">Open ›</span><span>{ASSETS[n]["ticker"]}</span></div></div>')
                clickable_cards(f'<div class="grid">{"".join(cards)}</div>', key=f"cards_{prefix}")

            st.markdown('<div class="sec">📊 World Indices <small>· click any card for the full deep-dive</small></div>',
                        unsafe_allow_html=True)
            card_grid(idx_names, "i")
            st.markdown('<div class="sec">🏦 Featured Equities <small>· click any card for the full deep-dive</small></div>',
                        unsafe_allow_html=True)
            card_grid(eq_names, "e")

        # ---------- FX panel ----------
        st.markdown(f'<div class="sec">💱 Live FX Rates Used <small>· 1 unit of native currency in {disp}</small></div>',
                    unsafe_allow_html=True)
        natives = sorted({m["currency"] for m in ASSETS.values()})
        fx_rows = []
        for c in natives:
            rate, method = md.latest_fx(c, disp)
            fx_rows.append({"From": c, "To": disp, "Rate": "1.0000" if c == disp else (f"{rate:,.4f}" if not math.isnan(rate) else "N/A"),
                            "Source": method})
        st.dataframe(pd.DataFrame(fx_rows), hide_index=True, width="stretch")
        if any("offline" in r["Source"] for r in fx_rows):
            st.warning("Some FX pairs could not be fetched live, so an approximate offline rate is shown for them.")


# =========================================================================== #
# TAB 2 — Asset Deep-Dive (Feature B in depth)
# =========================================================================== #
with tabs[T_DD]:
    if is_open(T_DD):
        if not available:
            st.info("Market data is loading or unavailable. Try **Refresh data now** in the sidebar.")
        else:
            if st.session_state.get("dd_pick") not in available:
                st.session_state.dd_pick = "Titan Company" if "Titan Company" in available else available[0]
            pick = st.selectbox("Choose an index or stock", available,
                                format_func=lambda n: f'{n} ({ASSETS[n]["ticker"]})', key="dd_pick")
            meta, d = ASSETS[pick], DATA[pick]
            stt, sc = d["stats"], d["score"]
            rate, method = md.latest_fx(meta["currency"], disp)

            c = st.columns(5)
            c[0].metric("Last close", md.fmt_price(stt["price"], disp), f"{stt['chg_1d']*100:+.2f}% 1D")
            c[1].metric("1-Month", md.fmt_pct(stt["chg_1m"]))
            c[2].metric(f"{period} return", md.fmt_pct(stt["chg_period"]))
            c[3].metric("Annual volatility", md.fmt_pct(stt["vol"], plus=False))
            c[4].metric("Max drawdown", md.fmt_pct(stt["max_dd"], plus=False))
            st.caption(f"Native currency **{meta['currency']}** → display **{disp}** · FX used: "
                       f"**{1.0 if meta['currency']==disp else rate:,.4f}** ({method}) · last data point "
                       f"{stt['last_date']:%d %b %Y} · 52-week range {md.fmt_price(stt['low_52w'], disp)} – "
                       f"{md.fmt_price(stt['high_52w'], disp)}")

            bench = md.benchmark_for(pick, meta)
            bench_df = DATA[bench]["df"] if bench in DATA and DATA[bench]["ok"] else None
            risk = md.risk_metrics(d["df"], bench_df, period)
            r = st.columns(4)
            r[0].metric("1-day VaR (95%)", md.fmt_pct(risk["var95"], plus=False),
                        help="On 95% of days in this window the daily loss was smaller than this (historical method).")
            r[1].metric("Expected shortfall (95%)", md.fmt_pct(risk["cvar95"], plus=False),
                        help="Average loss on the worst 5% of days (CVaR).")
            r[2].metric(f"Beta vs {bench}", "N/A" if math.isnan(risk["beta"]) else f"{risk['beta']:.2f}",
                        help="How much this asset tends to move when its benchmark moves 1%. Above 1 = more volatile.")
            r[3].metric("Sortino ratio", "N/A" if math.isnan(risk["sortino"]) else f"{risk['sortino']:.2f}",
                        help="Annual return divided by downside volatility only. Higher is better.")

            left, right = st.columns([2.2, 1])
            with left:
                full = d["df"].copy()
                full["SMA50"] = full["Close"].rolling(50).mean()
                full["SMA200"] = full["Close"].rolling(200).mean()
                full["RSI"] = md.rsi(full["Close"])
                view = md.slice_period(full, period)
                fig = make_subplots(rows=3, cols=1, shared_xaxes=True, row_heights=[0.62, 0.18, 0.20], vertical_spacing=0.03)
                fig.add_trace(go.Candlestick(x=view.index, open=view["Open"], high=view["High"], low=view["Low"],
                                             close=view["Close"], name="Price", increasing_line_color=GREEN,
                                             decreasing_line_color=RED, increasing_fillcolor=GREEN,
                                             decreasing_fillcolor=RED), row=1, col=1)
                fig.add_trace(go.Scatter(x=view.index, y=view["SMA50"], name="50-day SMA", line=dict(color=BLUE, width=1.5)), row=1, col=1)
                fig.add_trace(go.Scatter(x=view.index, y=view["SMA200"], name="200-day SMA", line=dict(color=AMBER, width=1.5)), row=1, col=1)
                if "Volume" in view and view["Volume"].fillna(0).sum() > 0:
                    vcol = [GREEN if c_ >= o_ else RED for c_, o_ in zip(view["Close"], view["Open"])]
                    fig.add_trace(go.Bar(x=view.index, y=view["Volume"], name="Volume", marker_color=vcol, opacity=0.5), row=2, col=1)
                fig.add_trace(go.Scatter(x=view.index, y=view["RSI"], name="RSI 14", line=dict(color=VIOLET, width=1.4)), row=3, col=1)
                for lvl, colr in ((70, RED), (50, "#475569"), (30, GREEN)):
                    fig.add_hline(y=lvl, line_dash="dot", line_color=colr, opacity=0.6, row=3, col=1)
                fig.update_layout(xaxis_rangeslider_visible=False,
                                  title=dict(text=f"{pick} · price in {disp}", font=dict(size=14)))
                fig.update_yaxes(title_text=SYM.strip(), row=1, col=1)
                fig.update_yaxes(title_text="Vol", row=2, col=1)
                fig.update_yaxes(title_text="RSI", range=[0, 100], row=3, col=1)
                show_chart(style_fig(fig, height=620), "dd_chart")

            with right:
                score = sc["score"]
                colr = md.score_color(score)
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number", value=0 if math.isnan(score) else score,
                    number={"font": {"size": 40, "family": "JetBrains Mono", "color": colr}},
                    title={"text": "Performance Health Score", "font": {"size": 13, "color": MUTED}},
                    gauge={"axis": {"range": [0, 100]}, "bar": {"color": colr, "thickness": 0.3}, "bgcolor": "#0F172A",
                           "steps": [{"range": [0, 50], "color": "rgba(239,68,68,0.18)"},
                                     {"range": [50, 75], "color": "rgba(245,158,11,0.18)"},
                                     {"range": [75, 100], "color": "rgba(16,185,129,0.18)"}]}))
                show_chart(style_fig(gauge, height=240, legend=False), "dd_gauge")
                st.markdown(f"<div style='text-align:center;font-weight:800;font-size:1.1rem;color:{colr}'>{sc['label']}</div>",
                            unsafe_allow_html=True)
                st.progress(0 if math.isnan(score) else int(round(score)) / 100)
                if sc["components"]:
                    comp = pd.DataFrame(sc["components"])
                    pillars = comp.groupby("Pillar", sort=False)[["Points", "Max"]].sum()
                    for p, row in pillars.iterrows():
                        st.markdown(f"<div style='display:flex;justify-content:space-between;font-size:0.85rem;color:{MUTED}'>"
                                    f"<span>{p}</span><span style='font-family:JetBrains Mono'>{row['Points']:.1f} / {row['Max']:.0f}</span></div>",
                                    unsafe_allow_html=True)
                        st.progress(float(row["Points"] / row["Max"]))

                st.markdown("**Fundamental snapshot**")
                fnd = md.fundamentals(meta["ticker"], meta["type"], meta["currency"], disp)
                st.dataframe(pd.DataFrame({"Metric": list(fnd.keys()), "Value": list(fnd.values())}),
                             hide_index=True, width="stretch")

            with st.expander("🧮 How This Score Was Calculated", expanded=False):
                if sc["components"]:
                    st.dataframe(pd.DataFrame(sc["components"]), hide_index=True, width="stretch")
                    st.markdown(
                        f"**Total = {sc['score']:.1f} / 100.** Trend uses the full 5-year history so the 200-day SMA is "
                        f"always available; momentum return, volatility and drawdown use the selected **{period}** window, "
                        f"computed on prices converted into **{disp}**. Bands: 🟢 75–100 · 🟡 50–74 · 🔴 0–49. "
                        "Full formulas are in the **Methodology** tab.")
                else:
                    st.write("Not enough price history to score this asset.")

            a1, a2 = st.columns(2)
            with a1:
                fnd_pdf = md.fundamentals(meta["ticker"], meta["type"], meta["currency"], disp)
                if rp is None:
                    st.caption("📄 PDF report: run `pip install -r requirements.txt` once to enable it.")
                else:
                    try:
                      pdf_bytes = rp.build_report(pick, meta, stt, sc, risk, bench, fnd_pdf,
                                                  md.slice_period(d["df"], period), disp, period)
                      st.download_button("📄 Download PDF research note", pdf_bytes, width="stretch",
                                         file_name=f"{pick.replace(' ', '_')}_research_note.pdf", mime="application/pdf")
                    except Exception as e:  # never let the report break the page
                      st.caption(f"PDF report unavailable right now ({type(e).__name__}).")
            with a2:
                on_list = any(w.get("asset") == pick for w in st.session_state.watchlist)
                if st.button("⭐ On your watchlist" if on_list else "⭐ Add to watchlist", width="stretch",
                             disabled=on_list, key="dd_watch"):
                    st.session_state.watchlist.append({"asset": pick, "above": 0.0, "below": 0.0})
                    st.toast(f"{pick} added to your watchlist")
                    st.rerun()

            st.markdown("---")
            render_launcher(pick, "dd")


# =========================================================================== #
# TAB 3 — Comparison Matrix (Feature C)
# =========================================================================== #
with tabs[T_CMP]:
    if is_open(T_CMP):
        if len(available) < 2:
            st.info("At least two assets with data are needed for a comparison.")
        else:
            defaults = [n for n in ["NIFTY 50", "S&P 500", "Titan Company", "HSBC Holdings"] if n in available][:4]
            if "cmp_sel" not in st.session_state:
                st.session_state.cmp_sel = defaults
            else:
                st.session_state.cmp_sel = [n for n in st.session_state.cmp_sel if n in available][:4]
            sel = st.multiselect("Select 2 to 4 assets to compare", available, max_selections=4, key="cmp_sel")
            if len(sel) < 2:
                st.warning("Pick at least two assets.")
            else:
                # ---------- Matrix ----------
                rows_def = [
                    ("Price / Level", lambda n: DATA[n]["stats"]["price"], lambda v: md.fmt_price(v, disp), None),
                    ("1-Day %", lambda n: DATA[n]["stats"]["chg_1d"], color_pct, "max"),
                    ("1-Month %", lambda n: DATA[n]["stats"]["chg_1m"], color_pct, "max"),
                    (f"{period} %", lambda n: DATA[n]["stats"]["chg_period"], color_pct, "max"),
                    ("Annual Volatility", lambda n: DATA[n]["stats"]["vol"], lambda v: md.fmt_pct(v, plus=False), "min"),
                    ("Return / Vol (Sharpe-like)", lambda n: DATA[n]["stats"]["ret_vol"],
                     lambda v: "N/A" if math.isnan(v) else f"{v:.2f}", "max"),
                    ("Max Drawdown", lambda n: DATA[n]["stats"]["max_dd"], lambda v: md.fmt_pct(v, plus=False), "max"),
                    ("Health Score", lambda n: DATA[n]["score"]["score"],
                     lambda v: f'<span style="color:{md.score_color(v)};font-weight:800">{v:.0f}</span>'
                     if not math.isnan(v) else "N/A", "max"),
                ]
                risk_c = {}
                for n in sel:
                    b = md.benchmark_for(n, ASSETS[n])
                    risk_c[n] = md.risk_metrics(DATA[n]["df"], DATA[b]["df"] if b in DATA and DATA[b]["ok"] else None, period)
                rows_def += [
                    ("1-day VaR 95%", lambda n: risk_c[n]["var95"], lambda v: md.fmt_pct(v, plus=False), "min"),
                    ("Beta vs home index", lambda n: risk_c[n]["beta"], lambda v: "N/A" if math.isnan(v) else f"{v:.2f}", None),
                    ("Sortino ratio", lambda n: risk_c[n]["sortino"], lambda v: "N/A" if math.isnan(v) else f"{v:.2f}", "max"),
                ]
                fund = {n: md.fundamentals(ASSETS[n]["ticker"], ASSETS[n]["type"], ASSETS[n]["currency"], disp) for n in sel}
                head = "".join(f"<th>{md.flag_img(ASSETS[n]['flag'], 12)}{html_lib.escape(n)}</th>" for n in sel)
                body = ""
                for label, getter, fmt, best in rows_def:
                    vals = {n: getter(n) for n in sel}
                    valid = {n: v for n, v in vals.items() if v is not None and not math.isnan(v)}
                    lead = None
                    if best and len(valid) >= 2:
                        lead = (max if best == "max" else min)(valid, key=valid.get)
                    cells = "".join(f"<td>{fmt(vals[n])}{'<span class=lead>★</span>' if n == lead else ''}</td>" for n in sel)
                    body += f"<tr><td>{label}</td>{cells}</tr>"
                for f_label in ["P/E (TTM)", "ROE", "Debt / Equity", "Market Cap"]:
                    body += f"<tr><td>{f_label}</td>" + "".join(f"<td>{fund[n][f_label]}</td>" for n in sel) + "</tr>"
                st.markdown(f'<div class="mx-wrap"><table class="mx"><thead><tr><th>Metric ({disp})</th>{head}</tr></thead>'
                            f"<tbody>{body}</tbody></table></div>", unsafe_allow_html=True)
                st.caption("★ marks the leader in each row (lowest volatility / VaR, shallowest drawdown, highest for the rest). "
                           "Beta is measured against each asset's home index (indices against the S&P 500). "
                           "Fundamentals come from Yahoo Finance and show N/A for indices.")

                # ---------- Normalised overlay ----------
                closes = pd.concat({n: md.slice_period(DATA[n]["df"], period)["Close"] for n in sel}, axis=1)
                closes = closes.sort_index().ffill().dropna()
                c1, c2 = st.columns([1.6, 1])
                with c1:
                    if not closes.empty:
                        norm = (closes / closes.iloc[0] - 1) * 100
                        fig = go.Figure()
                        for i, n in enumerate(sel):
                            fig.add_trace(go.Scatter(x=norm.index, y=norm[n], name=n, mode="lines",
                                                     line=dict(width=2.2, color=SERIES_COLORS[i % len(SERIES_COLORS)]),
                                                     hovertemplate=f"{n}: %{{y:+.2f}}%<extra></extra>"))
                        fig.add_hline(y=0, line_color="#475569", line_dash="dot")
                        fig.update_layout(title=dict(text=f"Normalised cumulative return from 0% · {disp} terms", font=dict(size=14)))
                        fig.update_yaxes(ticksuffix="%")
                        show_chart(style_fig(fig, height=430), "cmp_norm")
                with c2:
                    rets = closes.pct_change().dropna()
                    if len(rets) > 5:
                        corr = rets.corr()
                        hm = go.Figure(go.Heatmap(z=corr.values, x=corr.columns, y=corr.index, zmin=-1, zmax=1,
                                                  colorscale=[[0, RED], [0.5, "#1E293B"], [1, GREEN]],
                                                  text=np.round(corr.values, 2), texttemplate="%{text}",
                                                  hovertemplate="%{y} vs %{x}: %{z:.2f}<extra></extra>"))
                        hm.update_layout(title=dict(text="Daily-return correlation", font=dict(size=14)))
                        hm.update_yaxes(autorange="reversed")
                        show_chart(style_fig(hm, height=430, legend=False).update_layout(hovermode="closest"), "cmp_corr")

                # ---------- Return spread ----------
                per = pd.Series({n: DATA[n]["stats"]["chg_period"] * 100 for n in sel})
                spread = per - per.mean()
                sp = go.Figure(go.Bar(x=spread.index, y=spread.values,
                                      marker_color=[GREEN if v >= 0 else RED for v in spread.values],
                                      text=[f"{v:+.1f} pp" for v in spread.values], textposition="outside", cliponaxis=False,
                                      hovertemplate="%{x}: %{y:+.2f} pp vs group average<extra></extra>"))
                sp.update_layout(title=dict(text=f"Return spread vs group average ({per.mean():+.1f}%) · {period}", font=dict(size=14)))
                sp.update_yaxes(ticksuffix=" pp")
                show_chart(style_fig(sp, height=300, legend=False).update_layout(hovermode="closest"), "cmp_spread")

                # ---------- Launchers ----------
                st.markdown('<div class="sec">⚡ Quick-Invest Launchers</div>', unsafe_allow_html=True)
                lc = st.columns(len(sel))
                for i, n in enumerate(sel):
                    with lc[i]:
                        with st.container(border=True):
                            render_launcher(n, f"cmp{i}")


# =========================================================================== #
# PROFILE, WATCHLIST & RESEARCH HELPERS
# =========================================================================== #
def native_last(name: str) -> float:
    """Last close in the asset's own trading currency (what a broker shows)."""
    raw = md.fetch_history(ASSETS[name]["ticker"], "5y")
    return float(raw["Close"].iloc[-1]) if not raw.empty else float("nan")


def native_price_str(name: str) -> str:
    ccy = ASSETS[name]["currency"]
    sym = md.currency_symbol(ccy) if ccy in md.CURRENCIES else ccy + " "
    v = native_last(name)
    return "N/A" if math.isnan(v) else f"{sym}{v:,.2f}"


def alert_status(w: dict) -> tuple[str, str]:
    px_n = native_last(w["asset"])
    if math.isnan(px_n):
        return "No data", MUTED
    if w.get("above") and px_n >= w["above"]:
        return f"🔔 Above {w['above']:,.2f}", GREEN
    if w.get("below") and px_n <= w["below"]:
        return f"🔔 Below {w['below']:,.2f}", RED
    if w.get("above") or w.get("below"):
        return "Watching", MUTED
    return "No alert set", MUTED


def initials(name: str) -> str:
    parts = [p for p in name.split() if p]
    return ("".join(p[0] for p in parts[:2]) or "👤").upper()


def render_profile_header() -> None:
    prof = st.session_state.profile
    name = prof.get("name") or "Investor"
    since = prof.get("since") or date.today().isoformat()
    if not prof.get("since"):
        st.session_state.profile = {**prof, "since": since}
    n_alerts = sum(1 for w in st.session_state.watchlist if w.get("above") or w.get("below"))
    n_hit = sum(1 for w in st.session_state.watchlist
                if w.get("asset") in DATA and DATA[w["asset"]]["ok"] and alert_status(w)[0].startswith("🔔"))
    st.markdown(
        f'<div class="prof"><div class="avatar">{html_lib.escape(initials(name))}</div>'
        f'<div><div class="pname">{html_lib.escape(name)}</div>'
        f'<div class="psub">Investor since {pd.Timestamp(since):%b %Y} · data saved in this browser only</div></div>'
        f'<div class="pstats"><div><b>{len(st.session_state.portfolio)}</b><span>Holdings</span></div>'
        f'<div><b>{len(st.session_state.watchlist)}</b><span>Watchlist</span></div>'
        f'<div><b>{n_alerts}</b><span>Alerts</span></div>'
        f'<div><b style="color:{AMBER if n_hit else TEXT}">{n_hit}</b><span>Triggered</span></div></div></div>',
        unsafe_allow_html=True)


def render_auto_case_study(name: str, ticker: str) -> None:
    """A case study built live from Yahoo Finance annual statements (no hand-typed numbers)."""
    if not ticker:
        st.info("Type a Yahoo Finance ticker, e.g. INFY.NS, MSFT or 7203.T.")
        return
    with st.spinner(f"Reading {name}'s annual reports from Yahoo Finance…"):
        fin = md.fetch_financials(ticker)
    if not fin:
        st.warning(f"Yahoo Finance has no annual statements for **{ticker}** right now (indices and some tickers have "
                   "none). Try another company, or try again in a minute.")
        return
    t, ccy = fin["table"].copy(), fin["currency"]
    yrs = list(t.index)
    st.markdown(f"## 🏢 Company Case Study: {html_lib.escape(fin['name'])}")
    st.caption(" · ".join(x for x in [ticker, fin["sector"], fin["industry"],
                                      f"annual figures in {ccy}, {yrs[0]}–{yrs[-1]}",
                                      "built automatically from Yahoo Finance statements"] if x))
    if fin["summary"]:
        with st.expander("What the company does"):
            st.write(fin["summary"])

    def m(col: str) -> pd.Series:
        return t[col] / t["Revenue"] * 100 if col in t else pd.Series(dtype=float)

    margins = pd.DataFrame({k: v for k, v in {
        "Gross margin": m("Gross Profit"), "EBITDA margin": m("EBITDA"),
        "Operating margin": m("Operating Income"), "Net margin": m("Net Income")}.items() if not v.empty})
    if "Equity" in t and "Net Income" in t:
        margins["ROE"] = t["Net Income"] / t["Equity"] * 100
    first, last = yrs[0], yrs[-1]
    span = len(yrs) - 1

    def cagr(col: str) -> float:
        if col not in t or span < 1 or t[col].iloc[0] <= 0 or t[col].iloc[-1] <= 0:
            return float("nan")
        return (t[col].iloc[-1] / t[col].iloc[0]) ** (1 / span) - 1

    k = st.columns(4)
    k[0].markdown(kpi(f"Revenue {last}", md.fmt_big(t["Revenue"].iloc[-1], ccy),
                      f"{cagr('Revenue')*100:+.1f}% a year since {first}" if not math.isnan(cagr('Revenue')) else "", 0.0),
                  unsafe_allow_html=True)
    if "Net Income" in t:
        k[1].markdown(kpi(f"Net profit {last}", md.fmt_big(t["Net Income"].iloc[-1], ccy),
                          f"{cagr('Net Income')*100:+.1f}% a year since {first}" if not math.isnan(cagr('Net Income')) else "",
                          0.1), unsafe_allow_html=True)
    for i, col in enumerate([c for c in ["Net margin", "ROE"] if c in margins][:2]):
        chg = (margins[col].iloc[-1] - margins[col].iloc[0]) * 100
        k[2 + i].markdown(kpi(f"{col} {last}", f"{margins[col].iloc[-1]:.1f}%",
                              f"<b style='color:{GREEN if chg >= 0 else RED}'>{chg:+.0f} bps</b> vs {first}", 0.2 + i * 0.1),
                          unsafe_allow_html=True)

    c1, c2 = st.columns(2)
    with c1:
        f1 = go.Figure()
        unit, div = ("₹ Cr", 1e7) if ccy == "INR" else (f"{ccy} bn", 1e9)
        for col, colr in (("Revenue", "#475569"), ("Net Income", GREEN)):
            if col in t:
                f1.add_trace(go.Bar(name=col, x=yrs, y=t[col] / div, marker_color=colr,
                                    text=[md.fmt_big(v, ccy) for v in t[col]], textposition="outside", cliponaxis=False,
                                    hovertemplate=f"%{{x}} {col}: %{{y:,.0f}} {unit}<extra></extra>"))
        f1.update_yaxes(tickformat=",.0f")
        f1.update_layout(barmode="group", title=dict(text=f"Scale: revenue & net profit ({unit})", font=dict(size=14)))
        show_chart(style_fig(f1, height=360).update_layout(hovermode="closest"), f"cs_scale_{ticker}")
    with c2:
        f2 = go.Figure()
        for i, col in enumerate(margins.columns):
            f2.add_trace(go.Scatter(name=col, x=yrs, y=margins[col], mode="lines+markers",
                                    line=dict(width=2.4, color=SERIES_COLORS[i % len(SERIES_COLORS)])))
        f2.update_yaxes(ticksuffix="%")
        f2.update_layout(title=dict(text="Margins & returns (%)", font=dict(size=14)))
        show_chart(style_fig(f2, height=360), f"cs_margin_{ticker}")

    # Plain-English read-out generated from the numbers
    notes = []
    g_rev, g_ni = cagr("Revenue"), cagr("Net Income")
    if not math.isnan(g_rev):
        notes.append(f"Revenue grew **{g_rev*100:.1f}% a year** from {first} to {last}"
                     + (f", while net profit grew **{g_ni*100:.1f}% a year**." if not math.isnan(g_ni) else "."))
        if not math.isnan(g_ni):
            notes.append("Profit grew faster than sales, a sign of **operating leverage** (costs growing slower than revenue)."
                         if g_ni > g_rev else "Profit grew slower than sales, so **margins were squeezed** over the period.")
    for col in ["Gross margin", "Operating margin", "Net margin"]:
        if col in margins:
            d = (margins[col].iloc[-1] - margins[col].iloc[0]) * 100
            notes.append(f"{col} {'expanded' if d >= 0 else 'compressed'} by **{abs(d):.0f} bps** "
                         f"({margins[col].iloc[0]:.1f}% → {margins[col].iloc[-1]:.1f}%).")
    if "ROE" in margins:
        notes.append(f"Return on equity is **{margins['ROE'].iloc[-1]:.1f}%** in {last}.")
    if "Total Debt" in t and "Equity" in t and t["Equity"].iloc[-1] > 0:
        notes.append(f"Debt / equity stands at **{t['Total Debt'].iloc[-1] / t['Equity'].iloc[-1]:.2f}x**.")
    st.markdown('<div class="callout"><b>Key takeaways (auto-generated from the figures)</b><br><br>'
                + "<br>".join("• " + n.replace("**", "") for n in notes) + "</div>", unsafe_allow_html=True)

    st.markdown("### 📋 Data table")
    show = t.copy()
    for col in show.columns:
        show[col] = [md.fmt_big(v, ccy) if pd.notna(v) else "N/A" for v in show[col]]
    for col in margins.columns:
        show[col] = [f"{v:.1f}%" if pd.notna(v) else "N/A" for v in margins[col]]
    st.dataframe(show.T, width="stretch")
    st.caption("Source: Yahoo Finance annual income statement and balance sheet. Figures can differ slightly from the "
               "company's own reports (e.g. consolidated vs standalone, exceptional items).")


# =========================================================================== #
# TAB — Profile › My Holdings
# =========================================================================== #
with tabs[T_PROFILE]:
    PROFILE_SUB = None
    if is_open(T_PROFILE):
        render_profile_header()
        PROFILE_SUB = make_subtabs(PROFILE_LABELS, "profile_tab")
if sub_open(PROFILE_SUB, 0):
    with PROFILE_SUB[0][0]:
        st.markdown('<div class="sec">💼 My Holdings <small>· saved only in this browser, nobody else can see it</small></div>',
                    unsafe_allow_html=True)
        holdable = [n for n in available if ASSETS[n]["type"] == "Equity"]
        with st.form("pf_add", clear_on_submit=True):
            f1, f2, f3, f4 = st.columns([2, 1, 1.3, 1])
            pf_asset = f1.selectbox("Stock", holdable, key="pf_asset") if holdable else None
            pf_qty = f2.number_input("Quantity", min_value=0.0, value=10.0, step=1.0, key="pf_qty")
            pf_buy = f3.number_input("Average buy price (in its own currency)", min_value=0.0, value=0.0, step=1.0,
                                     key="pf_buy", help="Enter 0 to use today's price.")
            f4.markdown("<div style='height:28px'></div>", unsafe_allow_html=True)
            pf_go = f4.form_submit_button("➕ Add holding", width="stretch")
        if pf_go and pf_asset and pf_qty > 0 and pf_buy > 0 and not (0.1 * native_last(pf_asset) <= pf_buy
                                                                     <= 10 * native_last(pf_asset)):
            st.error(f"{pf_asset} trades near {native_last(pf_asset):,.2f} ({ASSETS[pf_asset]['currency']}). A buy price of "
                     f"{pf_buy:,.2f} looks like a typo, so it wasn't added. Enter the price per share you paid.")
        elif pf_go and pf_asset and pf_qty > 0:
            price_now = native_last(pf_asset)
            st.session_state.portfolio.append({"asset": pf_asset, "qty": float(pf_qty),
                                               "buy": float(pf_buy) if pf_buy > 0 else price_now})
            st.rerun()

        holdings = [h for h in st.session_state.portfolio if h.get("asset") in DATA and DATA[h["asset"]]["ok"]]
        if not holdings:
            st.info("Add your first holding above. Tip: enter the price you paid per share in the stock's own currency "
                    "(₹ for NSE stocks, $ for US stocks); everything is then shown in your chosen display currency.")
        else:
            rows = []
            for h in holdings:
                n, meta = h["asset"], ASSETS[h["asset"]]
                rate, _ = md.latest_fx(meta["currency"], disp)
                rate = 1.0 if meta["currency"] == disp else rate
                px_n = native_last(n)
                value = h["qty"] * px_n * rate
                cost = h["qty"] * h["buy"] * rate
                rows.append({"Stock": n, "Country": md.country_of(meta), "Currency": meta["currency"],
                             "Qty": h["qty"], "Buy price": h["buy"], "Last price": px_n,
                             f"Value ({disp})": value, f"P&L ({disp})": value - cost,
                             "P&L %": (value / cost - 1) * 100 if cost else float("nan"),
                             f"Today ({disp})": value - value / (1 + DATA[n]["stats"]["chg_1d"])})
            pf = pd.DataFrame(rows)
            tot_v, tot_pl, tot_day = pf[f"Value ({disp})"].sum(), pf[f"P&L ({disp})"].sum(), pf[f"Today ({disp})"].sum()
            tot_cost = tot_v - tot_pl
            k = st.columns(4)
            k[0].markdown(kpi("Portfolio value", md.fmt_amount(tot_v, disp), f"{len(pf)} holdings", 0.0), unsafe_allow_html=True)
            k[1].markdown(kpi("Total P&L", f"{'+' if tot_pl >= 0 else '−'}{md.fmt_amount(abs(tot_pl), disp)}",
                              f"<b style='color:{GREEN if tot_pl >= 0 else RED}'>{(tot_pl / tot_cost * 100) if tot_cost else 0:+.2f}%</b> on cost",
                              0.1), unsafe_allow_html=True)
            k[2].markdown(kpi("Today", f"{'+' if tot_day >= 0 else '−'}{md.fmt_amount(abs(tot_day), disp)}",
                              f"<b style='color:{GREEN if tot_day >= 0 else RED}'>{(tot_day / (tot_v - tot_day) * 100) if tot_v != tot_day else 0:+.2f}%</b>",
                              0.2), unsafe_allow_html=True)
            foreign = pf.loc[pf["Currency"] != disp, f"Value ({disp})"].sum()
            k[3].markdown(kpi("Foreign-currency exposure", f"{foreign / tot_v * 100:.1f}%" if tot_v else "0%",
                              f"of value not in {disp}", 0.3), unsafe_allow_html=True)

            odd = pf[(pf["Buy price"] < 0.1 * pf["Last price"]) | (pf["Buy price"] > 10 * pf["Last price"])]
            if not odd.empty:
                st.warning("Check the buy price of: " + ", ".join(odd["Stock"]) + ". It is far from today's price "
                           "(maybe a typo), so P&L looks extreme. Remove it below and add it again.")
            show = pf.copy()
            st.dataframe(
                show, hide_index=True, width="stretch",
                column_config={
                    "Buy price": st.column_config.NumberColumn(format="%.2f"),
                    "Last price": st.column_config.NumberColumn(format="%.2f"),
                    f"Value ({disp})": st.column_config.NumberColumn(format="%,.0f"),
                    f"P&L ({disp})": st.column_config.NumberColumn(format="%,.0f"),
                    "P&L %": st.column_config.NumberColumn(format="%+.2f%%"),
                    f"Today ({disp})": st.column_config.NumberColumn(format="%,.0f"),
                })

            c1, c2 = st.columns(2)
            for col, by, title, key in ((c1, "Country", "Allocation by country", "pf_country"),
                                        (c2, "Currency", "Allocation by currency (currency risk)", "pf_ccy")):
                with col:
                    grp = pf.groupby(by)[f"Value ({disp})"].sum().sort_values(ascending=False)
                    pie = go.Figure(go.Pie(labels=grp.index, values=grp.values, hole=0.55, sort=False,
                                           marker=dict(colors=SERIES_COLORS[: len(grp)], line=dict(color="#0B1120", width=2)),
                                           textinfo="label+percent",
                                           hovertemplate="%{label}: %{percent}<extra></extra>"))
                    pie.update_layout(title=dict(text=title, font=dict(size=14)))
                    show_chart(style_fig(pie, height=330, legend=False).update_layout(hovermode="closest"), key)

            # Currency-risk stress test + portfolio risk
            st.markdown('<div class="sec">🧯 Currency risk & portfolio risk</div>', unsafe_allow_html=True)
            shock = st.slider(f"If the {disp} gets stronger against every other currency by…", 1, 20, 5, format="%d%%",
                              key="pf_shock")
            fx_loss = foreign * (1 - 1 / (1 + shock / 100))
            st.markdown(f"…your foreign holdings would be worth about **{md.fmt_amount(fx_loss, disp)} less** in {disp} "
                        f"(**{fx_loss / tot_v * 100:.2f}%** of the portfolio), even if their share prices didn't move."
                        if foreign > 0 else f"All holdings are priced in {disp}, so there is no currency risk.")
            px = pd.concat({h["asset"]: md.slice_period(DATA[h["asset"]]["df"], period)["Close"] for h in holdings},
                           axis=1).sort_index().ffill().dropna()
            if len(px) > 25:
                weights = pf.groupby("Stock")[f"Value ({disp})"].sum() / tot_v
                port_ret = (px.pct_change().dropna()[weights.index] * weights).sum(axis=1)
                port_curve = (1 + port_ret).cumprod()
                var95 = -float(np.quantile(port_ret, 0.05))
                vol = float(port_ret.std() * math.sqrt(md.TRADING_DAYS))
                dd = float((port_curve / port_curve.cummax() - 1).min())
                r = st.columns(3)
                r[0].metric("1-day VaR (95%)", f"{md.fmt_pct(var95, plus=False)} ≈ {md.fmt_amount(var95 * tot_v, disp)}",
                            help="On 95% of days the portfolio's daily loss was smaller than this.")
                r[1].metric("Annual volatility", md.fmt_pct(vol, plus=False))
                r[2].metric(f"Max drawdown ({period})", md.fmt_pct(dd, plus=False))
                curve = go.Figure(go.Scatter(x=port_curve.index, y=(port_curve - 1) * 100, mode="lines",
                                             line=dict(color=BLUE, width=2), name="Portfolio",
                                             hovertemplate="%{x|%d %b %Y}: %{y:+.2f}%<extra></extra>"))
                curve.add_hline(y=0, line_color="#475569", line_dash="dot")
                curve.update_yaxes(ticksuffix="%")
                curve.update_layout(title=dict(text=f"Today's mix, back-tested over {period} ({disp} terms)", font=dict(size=14)))
                show_chart(style_fig(curve, height=300, legend=False), "pf_curve")

            st.markdown("**Remove a holding**")
            r1, r2 = st.columns([3, 1])
            labels = [f"{i+1}. {h['asset']} · {h['qty']:g} @ {h['buy']:,.2f}" for i, h in enumerate(st.session_state.portfolio)]
            rm = r1.selectbox("Holding", labels, key="pf_rm", label_visibility="collapsed")
            if r2.button("🗑️ Remove", width="stretch", key="pf_rm_btn") and rm:
                st.session_state.portfolio.pop(labels.index(rm))
                st.rerun()
            st.caption("P&L uses today's FX rate for both cost and value, so it shows the share-price gain; the "
                       "currency stress test above shows the separate FX risk.")


# =========================================================================== #
# WATCHLIST: pop-up alerts, side panel, multi-chart screen
# =========================================================================== #
# Pop-up alerts once per visit, whichever tab is open
for _w in st.session_state.watchlist:
    if _w.get("asset") in DATA and DATA[_w["asset"]]["ok"]:
        _txt, _ = alert_status(_w)
        _id = f"{_w['asset']}|{_w.get('above')}|{_w.get('below')}"
        if _txt.startswith("🔔") and _id not in st.session_state.alerts_shown:
            st.toast(f"{_w['asset']}: price is {_txt[2:].lower()}", icon="🔔")
            st.session_state.alerts_shown.add(_id)

# ---------- Sidebar: profile chip + watchlist (always visible, "aside") ----------
with PROFILE_BOX:
    _pname = st.session_state.profile.get("name") or "My Profile"
    _chip = (f'<div class="pchip" data-name="tab:{T_PROFILE}" role="button" tabindex="0" title="Open your profile">'
             f'<div class="avatar sm">{html_lib.escape(initials(_pname) if _pname != "My Profile" else "👤")}</div>'
             f'<div><div class="pname sm">{html_lib.escape(_pname)}</div>'
             f'<div class="psub">💼 {len(st.session_state.portfolio)} holdings · 🔔 '
             f'{sum(1 for w in st.session_state.watchlist if w.get("above") or w.get("below"))} alerts</div></div>'
             f'<div class="go-arrow">›</div></div>')
    clickable_cards(_chip, key="profile_chip")

with WATCH_BOX:
    st.markdown("### ⭐ Watchlist")
    _wl = [w for w in st.session_state.watchlist if w.get("asset") in DATA and DATA[w["asset"]]["ok"]]
    if _wl:
        rows = []
        for w in _wl:
            n = w["asset"]
            chg = DATA[n]["stats"]["chg_1d"]
            txt, _c = alert_status(w)
            bell = "🔔" if txt.startswith("🔔") else ("⏰" if (w.get("above") or w.get("below")) else "")
            rows.append(
                f'<div class="wrow" data-name="{html_lib.escape(n, quote=True)}" role="button" tabindex="0" '
                f'title="{html_lib.escape(n, quote=True)} · {html_lib.escape(txt, quote=True)}">'
                f'<span class="wn">{md.flag_img(ASSETS[n]["flag"], 11)}{html_lib.escape(n)} {bell}</span>'
                f'<span class="wp">{native_price_str(n)}</span>'
                f'<span class="wc" style="color:{GREEN if chg >= 0 else RED}">{chg*100:+.2f}%</span></div>')
        clickable_cards("".join(rows), key="side_wl")
        st.caption("Click a name to open it · 📺 Multi-Chart shows 6 at once")
    else:
        st.caption("Nothing here yet. Add a stock below or press ⭐ in Asset Deep-Dive.")
    with st.expander("➕ Add stock / set price alert"):
        with st.form("wl_add", clear_on_submit=True):
            wl_asset = st.selectbox("Index or stock", available, key="wl_asset") if available else None
            wl_above = st.number_input("Alert if price rises above", min_value=0.0, value=0.0, step=1.0, key="wl_above",
                                       help="In the asset's own currency (as your broker shows it). 0 = no alert.")
            wl_below = st.number_input("Alert if price falls below", min_value=0.0, value=0.0, step=1.0, key="wl_below",
                                       help="In the asset's own currency. 0 = no alert.")
            wl_go = st.form_submit_button("⭐ Save to watchlist", width="stretch")
        px_chk = native_last(wl_asset) if wl_go and wl_asset else float("nan")
        bad = [v for v in (wl_above, wl_below) if v and not math.isnan(px_chk) and not (0.3 * px_chk <= v <= 3 * px_chk)]
        if wl_go and wl_asset and bad:
            st.error(f"{wl_asset} trades near {px_chk:,.2f}. An alert at {bad[0]:,.2f} looks like a typo, so it wasn't "
                     "saved. Enter a level in the same currency as the price.")
        elif wl_go and wl_asset:
            st.session_state.watchlist = [w for w in st.session_state.watchlist if w.get("asset") != wl_asset]
            st.session_state.watchlist.append({"asset": wl_asset, "above": float(wl_above), "below": float(wl_below)})
            st.rerun()
        if _wl:
            rm = st.selectbox("Remove", [w["asset"] for w in _wl], key="wl_rm")
            if st.button("🗑️ Remove from watchlist", width="stretch", key="wl_rm_btn"):
                st.session_state.watchlist = [w for w in st.session_state.watchlist if w.get("asset") != rm]
                st.rerun()


# =========================================================================== #
# TAB — Multi-Chart (watchlist on one screen)
# =========================================================================== #
with tabs[T_MULTI]:
    if is_open(T_MULTI):
        wl_names = [w["asset"] for w in st.session_state.watchlist if w.get("asset") in available]
        fallback = [n for n in ["NIFTY 50", "S&P 500", "Nikkei 225", "FTSE 100", "DAX", "Hang Seng"] if n in available]
        start = (wl_names + [n for n in fallback if n not in wl_names])[:6]
        st.markdown('<div class="sec">📺 Multi-Chart <small>· your watchlist, up to 6 charts on one screen</small></div>',
                    unsafe_allow_html=True)
        h1, h2 = st.columns([4, 1])
        if "mc_sel" not in st.session_state or st.session_state.get("mc_wl_sig") != wl_names:
            st.session_state.mc_sel = start          # watchlist changed: show it again
            st.session_state.mc_wl_sig = wl_names
        else:
            st.session_state.mc_sel = [n for n in st.session_state.mc_sel if n in available][:6]
        mc = h1.multiselect("Charts on screen", available, max_selections=6, key="mc_sel",
                            help="Starts with your watchlist; top it up with any index or stock.")
        if "mc_cols" not in st.session_state:
            st.session_state.mc_cols = 3
        ncol = h2.radio("Per row", [2, 3], horizontal=True, key="mc_cols")
        if not wl_names:
            st.caption("Your watchlist is empty, so world indices are shown. Add stocks from the ⭐ Watchlist panel on the left.")
        alerts = {w["asset"]: w for w in st.session_state.watchlist}
        for r0 in range(0, len(mc), ncol):
            cols = st.columns(ncol)
            for j, n in enumerate(mc[r0:r0 + ncol]):
                with cols[j]:
                    meta = ASSETS[n]
                    raw = md.fetch_history(meta["ticker"], "5y")
                    view = md.slice_period(raw, period) if not raw.empty else raw
                    stt = DATA[n]["stats"]
                    up = stt["chg_1d"] >= 0
                    txt, colr = alert_status(alerts[n]) if n in alerts else ("", MUTED)
                    clickable_cards(
                        f'<div class="mhead" data-name="{html_lib.escape(n, quote=True)}" role="button" tabindex="0" '
                        f'title="Open {html_lib.escape(n, quote=True)} in Asset Deep-Dive">'
                        f'<span class="mn">{md.flag_img(meta["flag"])}{html_lib.escape(n)}</span>'
                        f'<span class="mp">{native_price_str(n)} <b style="color:{GREEN if up else RED}">'
                        f'{stt["chg_1d"]*100:+.2f}%</b></span></div>', key=f"mc_head_{n}")
                    if view.empty:
                        st.caption("No data.")
                        continue
                    pchg = view["Close"].iloc[-1] / view["Close"].iloc[0] - 1
                    line_c = GREEN if pchg >= 0 else RED
                    fig = go.Figure(go.Scatter(x=view.index, y=view["Close"], mode="lines", line=dict(color=line_c, width=1.8),
                                               hovertemplate="%{x|%d %b %Y}: %{y:,.2f}<extra></extra>"))
                    w = alerts.get(n, {})
                    lo_v, hi_v = float(view["Close"].min()), float(view["Close"].max())
                    for lvl, c_, lab in ((w.get("above"), GREEN, "alert ▲"), (w.get("below"), RED, "alert ▼")):
                        if lvl and lo_v * 0.7 <= lvl <= hi_v * 1.3:  # far-away levels would squash the chart
                            fig.add_hline(y=lvl, line_dash="dot", line_color=c_, opacity=0.8,
                                          annotation_text=f"{lab} {lvl:,.0f}", annotation_font_color=c_,
                                          annotation_font_size=10)
                    fig.update_layout(title=dict(text=f"{period} {pchg*100:+.1f}% · {meta['currency']}"
                                                      + (f" · {txt}" if txt and txt != 'No alert set' else ""),
                                                 font=dict(size=12, color=MUTED)),
                                      margin=dict(l=6, r=6, t=34, b=6))
                    style_fig(fig, height=230 if ncol == 3 else 280, legend=False)
                    fig.update_layout(margin=dict(l=6, r=6, t=34, b=6), hovermode="closest")
                    fig.update_xaxes(showspikes=False, nticks=4)
                    fig.update_yaxes(nticks=4)
                    show_chart(fig, f"mc_chart_{n}")
        if mc:
            st.caption("Prices in each asset's own currency, so alert lines match your broker. Click a chart's title to "
                       "open its full analysis. Set alerts from the ⭐ Watchlist panel.")


# =========================================================================== #
# TAB — Profile › My Alerts and My Data
# =========================================================================== #
if sub_open(PROFILE_SUB, 1):
    with PROFILE_SUB[0][1]:
        st.markdown('<div class="sec">🔔 My Alerts</div>', unsafe_allow_html=True)
        al = [w for w in st.session_state.watchlist if w.get("asset") in ASSETS]
        if not al:
            st.info("No alerts yet. Use **➕ Add stock / set price alert** in the ⭐ Watchlist panel on the left.")
        else:
            rows = []
            for w in al:
                txt, _ = alert_status(w) if w["asset"] in DATA and DATA[w["asset"]]["ok"] else ("No data", MUTED)
                rows.append({"Asset": w["asset"], "Last price": native_price_str(w["asset"]),
                             "Alert above": w.get("above") or None, "Alert below": w.get("below") or None,
                             "Status": txt})
            st.dataframe(pd.DataFrame(rows), hide_index=True, width="stretch",
                         column_config={"Alert above": st.column_config.NumberColumn(format="%,.2f"),
                                        "Alert below": st.column_config.NumberColumn(format="%,.2f")})
            st.caption("🔔 = the price has crossed your level. You also get a pop-up when you open the site.")

if sub_open(PROFILE_SUB, 2):
    with PROFILE_SUB[0][2]:
        st.markdown('<div class="sec">⚙️ My Data</div>', unsafe_allow_html=True)
        with st.form("profile_form"):
            nm = st.text_input("Display name", value=st.session_state.profile.get("name", ""), max_chars=40,
                               placeholder="e.g. Aayush")
            if st.form_submit_button("Save", width="stretch"):
                st.session_state.profile = {**st.session_state.profile, "name": nm.strip()}
                st.rerun()
        st.markdown("Your holdings, watchlist and name live **only in this browser**. Download a backup to move them "
                    "to another device, then upload it there.")
        backup = json.dumps({"portfolio": st.session_state.portfolio, "watchlist": st.session_state.watchlist,
                             "profile": st.session_state.profile}, indent=2)
        st.download_button("⬇️ Download my data (backup)", backup.encode(), file_name="my_markets_data.json",
                           mime="application/json", width="stretch")
        up = st.file_uploader("Restore from a backup file", type=["json"], key="restore_file")
        if up is not None and st.button("♻️ Restore this backup", width="stretch"):
            try:
                data_in = json.loads(up.getvalue().decode("utf-8"))
                st.session_state.portfolio = [h for h in data_in.get("portfolio", []) if isinstance(h, dict)]
                st.session_state.watchlist = [w for w in data_in.get("watchlist", []) if isinstance(w, dict)]
                if isinstance(data_in.get("profile"), dict):
                    st.session_state.profile = data_in["profile"]
                st.success("Restored.")
                st.rerun()
            except (ValueError, AttributeError):
                st.error("That file isn't a valid backup.")
        if st.button("🧹 Clear all my data from this browser", width="stretch"):
            st.session_state.portfolio, st.session_state.watchlist, st.session_state.profile = [], [], {}
            st.rerun()

# =========================================================================== #
# TAB — Research › News Timeline (Feature D)
# =========================================================================== #
with tabs[T_RESEARCH]:
    RESEARCH_SUB = make_subtabs(RESEARCH_LABELS, "research_tab") if is_open(T_RESEARCH) else None
if sub_open(RESEARCH_SUB, 1):
    with RESEARCH_SUB[0][1]:
        st.markdown('<div class="sec">📰 Trusted-Publication Catalyst Timeline</div>', unsafe_allow_html=True)
        st.caption("Only headlines from: " + ", ".join(nf.TRUSTED_SOURCES.keys()))
        eq_all = [n for n in ASSETS if ASSETS[n]["type"] == "Equity"]
        n1, n2, n3 = st.columns([1.3, 1, 1.4])
        with n1:
            company_choice = st.selectbox("Company", eq_all + ["✏️ Other company…"], key="news_co")
            if company_choice == "✏️ Other company…":
                q_name = st.text_input("Company name to search", value="Infosys", key="news_custom")
                q_ticker = st.text_input("Yahoo ticker for the price chart (optional)", value="INFY.NS", key="news_custom_tk").strip().upper()
                q_ccy = "INR" if q_ticker.endswith((".NS", ".BO")) else "USD"
            else:
                q_name = ASSETS[company_choice].get("news", company_choice)
                q_ticker, q_ccy = ASSETS[company_choice]["ticker"], ASSETS[company_choice]["currency"]
        with n2:
            mode = st.radio("Date filter", ["Year", "Custom range"], horizontal=True, key="news_mode")
        with n3:
            today = date.today()
            if mode == "Year":
                yr = st.selectbox("Year", [2026, 2025, 2024, 2023, 2022], index=0, key="news_year")
                start, end = date(yr, 1, 1), min(date(yr, 12, 31), today)
            else:
                rng = st.date_input("Custom range", value=(today - timedelta(days=90), today),
                                    min_value=date(2015, 1, 1), max_value=today, key="news_range")
                if isinstance(rng, (list, tuple)) and len(rng) == 2:
                    start, end = rng
                else:
                    start, end = today - timedelta(days=90), today

        with st.spinner(f"Scanning trusted publications for “{q_name}”…"):
            news, raw_n = nf.fetch_trusted_news(q_name, start, end)

        # Price chart for exactly the same window, with news markers
        px_df = md.get_converted(q_ticker, q_ccy, disp) if q_ticker else pd.DataFrame()
        if not px_df.empty:
            win = px_df[(px_df.index >= pd.Timestamp(start)) & (px_df.index <= pd.Timestamp(end))]
        else:
            win = pd.DataFrame()

        if not win.empty:
            fig = go.Figure()
            fig.add_trace(go.Scatter(x=win.index, y=win["Close"], name=f"{q_name} price ({disp})",
                                     line=dict(color=BLUE, width=2)))
            dr = win["Close"].pct_change().dropna()
            big = dr.abs().nlargest(min(6, len(dr)))
            fig.add_trace(go.Scatter(
                x=big.index, y=win["Close"].reindex(big.index), mode="markers", name="Biggest daily moves",
                marker=dict(size=11, symbol=["triangle-up" if dr[i] > 0 else "triangle-down" for i in big.index],
                            color=[GREEN if dr[i] > 0 else RED for i in big.index], line=dict(width=1, color="#0B1120")),
                hovertemplate="%{x|%d %b %Y}<br>Move: %{customdata:+.2f}%<extra></extra>",
                customdata=[dr[i] * 100 for i in big.index]))
            if not news.empty:
                nd = news.copy()
                nd["y"] = [win["Close"].asof(d) if d >= win.index[0] else win["Close"].iloc[0] for d in nd["Date"]]
                fig.add_trace(go.Scatter(
                    x=nd["Date"], y=nd["y"], mode="markers", name="Trusted headline",
                    marker=dict(size=8, color=AMBER, symbol="circle", line=dict(width=1, color="#0B1120")),
                    customdata=np.stack([nd["Publication"], nd["Headline"].str.slice(0, 90)], axis=-1),
                    hovertemplate="%{x|%d %b %Y} · %{customdata[0]}<br>%{customdata[1]}<extra></extra>"))
            fig.update_layout(title=dict(text=f"{q_name}: {start:%d %b %Y} → {end:%d %b %Y}", font=dict(size=14)),
                              hovermode="closest")
            show_chart(style_fig(fig, height=420), "news_chart")
            st.caption("🟡 dots = trusted headlines (hover to read) · ▲▼ = the six largest one-day price moves in this window.")
        elif q_ticker:
            st.info("No price data for this window (the ticker may be wrong, or the range is before its listing).")

        if news.empty:
            st.warning(f"No trusted-publication headlines found for “{q_name}” in this window "
                       f"({raw_n} raw results scanned). Try a wider range or a different company name. "
                       "If this keeps happening, Google News may be rate-limiting; try again in a few minutes.")
        else:
            st.markdown(f"**{len(news)} trusted headlines** (filtered from {raw_n} raw results)")
            pubs = sorted(news["Publication"].unique())
            pick_pubs = st.multiselect("Filter publications", pubs, default=pubs, key="news_pubs")
            shown = news[news["Publication"].isin(pick_pubs)]
            cards = []
            for i, r in enumerate(shown.head(60).itertuples(index=False)):
                col = nf.SOURCE_COLORS.get(r.Publication, MUTED)
                cards.append(
                    f'<div class="news" style="animation-delay:{min(i, 15)*0.03:.2f}s">'
                    f'<a href="{nf.clean_text(r.Link)}" target="_blank" rel="noopener noreferrer">{nf.clean_text(r.Headline)}</a>'
                    f'<div class="meta"><span class="pub" style="color:{col};border-color:{col}66">{r.Publication}</span>'
                    f"<span>{r.Date:%d %b %Y}</span></div></div>")
            st.markdown("".join(cards), unsafe_allow_html=True)
            if len(shown) > 60:
                st.caption(f"Showing the 60 most recent of {len(shown)}. Download the full list below.")
            st.download_button("⬇️ Download headlines (CSV)", shown.to_csv(index=False).encode(),
                               file_name=f"{q_name.replace(' ', '_')}_news_{start}_{end}.csv", mime="text/csv")


# =========================================================================== #
# TAB — Research › Titan Case Study (Feature E)
# =========================================================================== #
if sub_open(RESEARCH_SUB, 0):
    with RESEARCH_SUB[0][0]:
        CS_TITAN = "💎 Titan Company · my FY25–FY26 model"
        cs_options = [CS_TITAN] + [f"🏢 {n}" for n in ASSETS if ASSETS[n]["type"] == "Equity" and n != "Titan Company"] \
            + ["✏️ Any other company…"]
        if st.session_state.get("cs_pick") not in cs_options:
            st.session_state.cs_pick = CS_TITAN
        cs_pick = st.selectbox("Choose a case study", cs_options, key="cs_pick",
                               help="Titan is my own hand-built model. Every other company is built live from its "
                                    "Yahoo Finance annual statements.")
        if cs_pick != CS_TITAN:
            if cs_pick == "✏️ Any other company…":
                cs_ticker = st.text_input("Yahoo Finance ticker", value="INFY.NS", key="cs_ticker").strip().upper()
                cs_name = cs_ticker
            else:
                cs_name = cs_pick[2:]
                cs_ticker = ASSETS[cs_name]["ticker"]
            render_auto_case_study(cs_name, cs_ticker)
    if cs_pick == CS_TITAN:
      with RESEARCH_SUB[0][0]:
        st.markdown("## 💎 Equity Research Case Study: Titan Company (FY25–FY26)")
        st.caption("BSE: 500114 · NSE: TITAN · Consolidated figures, ₹ crore, as compiled in my fundamental model.")

        titan = pd.DataFrame({
            "Metric": ["Revenue", "PAT", "ROE", "Gross Margin", "Core EBITDA Margin", "Gold on Loan"],
            "FY25": [60456, 3337, 28.71, 21.50, 9.42, 7810],
            "FY26": [87584, 5073, 32.31, 19.73, 9.54, 16070],
            "Unit": ["₹ Cr", "₹ Cr", "%", "%", "%", "₹ Cr"],
        })
        titan["Change"] = [
            f"{(b/a-1)*100:+.2f}%" if u == "₹ Cr" else f"{(b-a)*100:+.0f} bps"
            for a, b, u in zip(titan["FY25"], titan["FY26"], titan["Unit"])
        ]

        k = st.columns(3) + st.columns(3)
        for i, r in titan.iterrows():
            fy25 = f"₹{r.FY25:,.0f} Cr" if r.Unit == "₹ Cr" else f"{r.FY25:.2f}%"
            fy26 = f"₹{r.FY26:,.0f} Cr" if r.Unit == "₹ Cr" else f"{r.FY26:.2f}%"
            good = not (r.Metric == "Gross Margin")
            k[i].markdown(kpi(r.Metric, fy26, f"from {fy25} · <b style='color:{GREEN if good else RED}'>{r.Change}</b>", i * 0.08),
                          unsafe_allow_html=True)

        c1, c2 = st.columns(2)
        with c1:
            f1 = go.Figure()
            for fy, colr in (("FY25", "#475569"), ("FY26", GREEN)):
                sub = titan[titan["Unit"] == "₹ Cr"]
                f1.add_trace(go.Bar(name=fy, x=sub["Metric"], y=sub[fy], marker_color=colr,
                                    text=[f"₹{v:,.0f}" for v in sub[fy]], textposition="outside"))
            f1.update_layout(barmode="group", title=dict(text="Scale: Revenue, PAT & Gold on Loan (₹ Cr)", font=dict(size=14)))
            show_chart(style_fig(f1, height=380).update_layout(hovermode="closest"), "titan_scale")
        with c2:
            f2 = go.Figure()
            sub = titan[titan["Unit"] == "%"]
            for fy, colr in (("FY25", "#475569"), ("FY26", BLUE)):
                f2.add_trace(go.Bar(name=fy, x=sub["Metric"], y=sub[fy], marker_color=colr,
                                    text=[f"{v:.2f}%" for v in sub[fy]], textposition="outside"))
            f2.update_layout(barmode="group", title=dict(text="Returns & margins (%)", font=dict(size=14)))
            f2.update_yaxes(ticksuffix="%")
            show_chart(style_fig(f2, height=380).update_layout(hovermode="closest"), "titan_margin")

        st.markdown("### 🧠 Analyst commentary")
        a1, a2 = st.columns(2)
        with a1:
            st.markdown(
                """<div class="callout"><b>Why Core EBITDA margin expanded while gross margin compressed</b><br><br>
Gross margin slipped <b>177 bps</b> (21.50% → 19.73%) as record gold prices inflated revenue with a low-margin
pass-through component and the mix tilted toward plain gold jewellery and coins, where making charges are thinner
than in studded jewellery.<br><br>
Yet Core EBITDA margin still rose <b>12 bps</b> (9.42% → 9.54%). The reason is <b>operating leverage</b>: revenue grew
<b>~45%</b> while the largely fixed cost base (store rent, employee costs, brand spend and corporate overheads) grew
much more slowly. Each extra rupee of gross profit therefore dropped through to EBITDA at a higher rate, more than
offsetting the lower gross margin. PAT growth of <b>~52%</b> outpacing revenue confirms the same leverage further down
the P&amp;L, and ROE improved to <b>32.31%</b>.</div>""",
                unsafe_allow_html=True)
        with a2:
            st.markdown(
                """<div class="callout"><b>How Gold on Loan hedges bullion price volatility</b><br><br>
Under a Gold Metal Loan, Titan borrows <i>physical gold</i> from banks to build jewellery inventory and repays in
gold (or its value at the prevailing price) at maturity. Because both the inventory <i>asset</i> and the loan
<i>liability</i> are denominated in gold, a move in the gold price changes both sides almost equally, so bullion
volatility largely nets off instead of hitting the P&amp;L. That is a <b>natural hedge</b>.<br><br>
It is also cheap funding: GML interest rates are typically well below rupee working-capital loans. The rise in
Gold on Loan from <b>₹7,810 Cr to ₹16,070 Cr (~2.1x)</b> means a much larger share of a fast-growing inventory is
hedged during a period of record gold prices, protecting margins and conserving cash.</div>""",
                unsafe_allow_html=True)

        st.markdown("### 📋 Data table")
        st.dataframe(titan, hide_index=True, width="stretch")

        if "Titan Company" in available:
            st.markdown("### 📈 Live market check")
            t = DATA["Titan Company"]
            c = st.columns(4)
            c[0].metric("TITAN last close", md.fmt_price(t["stats"]["price"], disp), f"{t['stats']['chg_1d']*100:+.2f}%")
            c[1].metric(f"{period} return", md.fmt_pct(t["stats"]["chg_period"]))
            c[2].metric("Health Score", f"{t['score']['score']:.0f} / 100")
            c[3].metric("Max drawdown", md.fmt_pct(t["stats"]["max_dd"], plus=False))


# =========================================================================== #
# TAB — Methodology
# =========================================================================== #
with tabs[T_METHOD]:
    if is_open(T_METHOD):
        st.markdown("## 📐 Methodology & Data Notes")
        st.markdown(
            f"""
**Currency conversion.** Each asset's daily OHLC is multiplied by that day's FX rate (`{{FROM}}{{TO}}=X` from Yahoo
Finance, else the inverse pair, else a cross through USD), forward-filled across holidays. Returns, volatility and
drawdowns are therefore true **{disp}-investor** figures, which include currency gains or losses.

**Performance Health Score (0–100).**

| Pillar | Check | Points |
|---|---|---|
| Trend Structure (35) | Price above 50-day SMA | 10 |
| | Price above 200-day SMA | 10 |
| | 50-day SMA above 200-day SMA (golden cross) | 10 |
| | 50-day SMA higher than 20 sessions ago | 5 |
| Momentum (35) | 14-day Wilder RSI: 50–70 → 20 · 70–80 → 14 · 40–50 → 12 · 30–40 → 6 · >80 → 6 · <30 → 2 | 20 |
| | Lookback return, linear from −10% (0) to +30% (15) | 15 |
| Risk Stability (30) | Annualised volatility, linear from 60% (0) to 15% (15) | 15 |
| | Maximum drawdown, linear from −40% (0) to −5% (15) | 15 |

Bands: 🟢 **75–100** Strong Outperformer · 🟡 **50–74** Neutral / Consolidating · 🔴 **0–49** Weak / High Risk.

**Comparison metrics.** Annualised volatility = std(daily returns) × √252. Return/Vol = mean daily return × 252 ÷
annualised volatility (a Sharpe-like ratio with a 0% risk-free rate). Maximum drawdown = worst peak-to-trough fall in
the window. Correlation = Pearson correlation of daily returns on common trading days.

**Risk metrics.** *1-day VaR (95%)* = the 5th percentile of daily returns in the window, shown as a loss (historical
method, no normal-distribution assumption). *Expected shortfall* = the average of the returns beyond that point.
*Beta* = cov(asset, benchmark) ÷ var(benchmark) using weekly returns (so markets in different time zones line up); equities use their home index (NIFTY 50,
S&P 500, FTSE 100, Nikkei 225, DAX, Hang Seng) and indices use the S&P 500. *Sortino* = annualised mean return ÷
annualised downside deviation (only negative days count, 0% target).

**Portfolio.** Holdings are valued at the last close × today's FX rate. P&L converts both cost and value at today's
FX, so it isolates the share-price gain; the currency stress test shows the separate FX risk. Portfolio VaR and
volatility back-test today's weights over the lookback window. Your portfolio and watchlist are stored only in your
own browser (localStorage); nothing is sent to a server.

**News filter.** Google News RSS is queried in ~quarterly windows and only items whose publisher name or domain
matches the trusted whitelist are kept, then de-duplicated.

**Data freshness.** Yahoo Finance quotes are typically delayed ~15 minutes and are cached here for 5 minutes.
"""
        )

browser_store()

# --------------------------------------------------------------------------- #
# Regulatory footer (always visible)
# --------------------------------------------------------------------------- #
st.markdown(
    """<div class="disclaimer"><b>⚖️ Disclaimer.</b> This website is an independent, educational market-analytics and
personal portfolio project. It is <b>not</b> registered with the Securities and Exchange Board of India (SEBI) as an
Investment Adviser or Research Analyst, is not a stock broker, and nothing here is investment advice, a research
report or a recommendation to buy or sell any security. Scores are mechanical summaries of past price behaviour and do
not predict future returns. Market data from Yahoo Finance may be delayed or inaccurate; news links belong to their
publishers. Broker buttons only open the broker's own website, where you log in and confirm any order yourself.
Investments in securities are subject to market risks; read all related documents carefully before investing.</div>""",
    unsafe_allow_html=True,
)
