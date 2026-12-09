"""
market_data.py
--------------
Everything that touches prices: the asset universe, Yahoo Finance downloads,
FX conversion, risk/return statistics and the 0-100 Performance Health Score.

All network calls are wrapped in try/except and cached with st.cache_data so the
app stays fast and never crashes when Yahoo Finance is slow or returns nothing.
"""

from __future__ import annotations

import math
from datetime import datetime, timedelta

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

# --------------------------------------------------------------------------- #
# 1. Asset universe
# --------------------------------------------------------------------------- #
# name -> metadata. "news" is the search phrase used by the News Timeline,
# "groww" is the slug of the stock's page on groww.in (Indian stocks only).
INDICES: dict[str, dict] = {
    "NIFTY 50": {"ticker": "^NSEI", "currency": "INR", "type": "Index", "flag": "🇮🇳"},
    "BSE Sensex": {"ticker": "^BSESN", "currency": "INR", "type": "Index", "flag": "🇮🇳"},
    "S&P 500": {"ticker": "^GSPC", "currency": "USD", "type": "Index", "flag": "🇺🇸"},
    "NASDAQ 100": {"ticker": "^NDX", "currency": "USD", "type": "Index", "flag": "🇺🇸"},
    "Nikkei 225": {"ticker": "^N225", "currency": "JPY", "type": "Index", "flag": "🇯🇵"},
    "FTSE 100": {"ticker": "^FTSE", "currency": "GBP", "type": "Index", "flag": "🇬🇧"},
    "DAX": {"ticker": "^GDAXI", "currency": "EUR", "type": "Index", "flag": "🇩🇪"},
    "Hang Seng": {"ticker": "^HSI", "currency": "HKD", "type": "Index", "flag": "🇭🇰"},
}

EQUITIES: dict[str, dict] = {
    "Titan Company": {"ticker": "TITAN.NS", "currency": "INR", "type": "Equity", "flag": "🇮🇳",
                      "news": "Titan Company", "groww": "titan-company-ltd"},
    "TCS": {"ticker": "TCS.NS", "currency": "INR", "type": "Equity", "flag": "🇮🇳",
            "news": "Tata Consultancy Services", "groww": "tata-consultancy-services-ltd"},
    "Reliance": {"ticker": "RELIANCE.NS", "currency": "INR", "type": "Equity", "flag": "🇮🇳",
                 "news": "Reliance Industries", "groww": "reliance-industries-ltd"},
    "HDFC Bank": {"ticker": "HDFCBANK.NS", "currency": "INR", "type": "Equity", "flag": "🇮🇳",
                  "news": "HDFC Bank", "groww": "hdfc-bank-ltd"},
    "Apple": {"ticker": "AAPL", "currency": "USD", "type": "Equity", "flag": "🇺🇸", "news": "Apple"},
    "NVIDIA": {"ticker": "NVDA", "currency": "USD", "type": "Equity", "flag": "🇺🇸", "news": "NVIDIA"},
    "HSBC Holdings": {"ticker": "HSBC", "currency": "USD", "type": "Equity", "flag": "🇬🇧", "news": "HSBC"},
}

# Display currencies: code -> (label, symbol)
CURRENCIES: dict[str, tuple[str, str]] = {
    "INR": ("INR (₹)", "₹"),
    "USD": ("USD ($)", "$"),
    "EUR": ("EUR (€)", "€"),
    "GBP": ("GBP (£)", "£"),
    "JPY": ("JPY (¥)", "¥"),
    "AED": ("AED (د.إ)", "د.إ "),
}

# Native currencies a custom ticker may be quoted in (superset of display list).
NATIVE_CURRENCIES = ["INR", "USD", "EUR", "GBP", "JPY", "HKD", "AED", "CNY", "CAD", "AUD", "CHF", "SGD", "KRW"]

# Rough offline FX rates (units per 1 USD). Used ONLY if Yahoo FX is unreachable,
# and the UI clearly labels them as approximate.
OFFLINE_USD_RATES = {
    "USD": 1.0, "INR": 88.0, "EUR": 0.86, "GBP": 0.75, "JPY": 150.0, "HKD": 7.78,
    "AED": 3.6725, "CNY": 7.1, "CAD": 1.38, "AUD": 1.52, "CHF": 0.80, "SGD": 1.29, "KRW": 1400.0,
}

PERIODS = {"1M": 30, "3M": 91, "6M": 182, "YTD": None, "1Y": 365, "3Y": 365 * 3, "5Y": 365 * 5}

TRADING_DAYS = 252


def all_assets(custom: dict | None = None) -> dict[str, dict]:
    """Preset indices + equities + any custom tickers the visitor added."""
    out = {**INDICES, **EQUITIES}
    if custom:
        out.update(custom)
    return out


def currency_symbol(code: str) -> str:
    return CURRENCIES.get(code, (code, code + " "))[1]


# --------------------------------------------------------------------------- #
# 2. Price downloads
# --------------------------------------------------------------------------- #
def _clean_history(df: pd.DataFrame) -> pd.DataFrame:
    """Drop timezone info and duplicate dates so series from different exchanges align."""
    if df is None or df.empty:
        return pd.DataFrame()
    df = df.copy()
    idx = pd.to_datetime(df.index)
    if getattr(idx, "tz", None) is not None:
        idx = idx.tz_localize(None)
    df.index = idx.normalize()
    df = df[~df.index.duplicated(keep="last")].sort_index()
    keep = [c for c in ["Open", "High", "Low", "Close", "Volume"] if c in df.columns]
    df = df[keep].dropna(subset=["Close"])
    return df


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_history_cached(ticker: str, period: str) -> pd.DataFrame:
    df = _clean_history(yf.Ticker(ticker).history(period=period, interval="1d", auto_adjust=True))
    if df.empty:
        raise ValueError(f"no data for {ticker}")  # errors are not cached, so a hiccup is retried next time
    return df


def fetch_history(ticker: str, period: str = "5y") -> pd.DataFrame:
    """Daily OHLCV history from Yahoo Finance. Returns an empty frame on any failure (failures are not cached)."""
    try:
        return _fetch_history_cached(ticker, period)
    except Exception:
        return pd.DataFrame()


@st.cache_data(ttl=3600, show_spinner=False)
def fetch_info(ticker: str) -> dict:
    """Fundamental snapshot from yf.Ticker(t).info (slow, so cached for 1 hour)."""
    try:
        info = yf.Ticker(ticker).info
        return dict(info) if info else {}
    except Exception:
        return {}


# --------------------------------------------------------------------------- #
# 3. FX conversion
# --------------------------------------------------------------------------- #
def _fx_close(pair: str) -> pd.Series:
    df = fetch_history(pair, "5y")
    if df.empty:
        return pd.Series(dtype=float)
    s = df["Close"].astype(float)
    return s[s > 0]


@st.cache_data(ttl=300, show_spinner=False)
def fx_series(from_ccy: str, to_ccy: str) -> tuple[pd.Series, str]:
    """
    Daily FX series: how many `to_ccy` for 1 `from_ccy`.

    Tries, in order:
      1. Direct pair      {FROM}{TO}=X
      2. Inverse pair     1 / {TO}{FROM}=X
      3. USD cross rate   ({FROM}USD) * (USD{TO})
      4. Offline approximate constant (clearly labelled)
    Returns (series, method_label). An empty series with method "same" means 1.0.
    """
    from_ccy, to_ccy = from_ccy.upper(), to_ccy.upper()
    if from_ccy == to_ccy:
        return pd.Series(dtype=float), "same"

    direct = _fx_close(f"{from_ccy}{to_ccy}=X")
    if not direct.empty:
        return direct, f"{from_ccy}{to_ccy}=X"

    inverse = _fx_close(f"{to_ccy}{from_ccy}=X")
    if not inverse.empty:
        return 1.0 / inverse, f"1 / {to_ccy}{from_ccy}=X"

    def usd_leg(ccy: str, to_usd: bool) -> pd.Series:
        """Series converting ccy->USD (to_usd=True) or USD->ccy."""
        if ccy == "USD":
            return pd.Series(dtype=float)
        a = _fx_close(f"{ccy}USD=X")
        b = _fx_close(f"USD{ccy}=X")
        if b.empty:
            b = _fx_close(f"{ccy}=X")  # Yahoo's short form of USD{ccy}
        if to_usd:
            return a if not a.empty else (1.0 / b if not b.empty else pd.Series(dtype=float))
        return b if not b.empty else (1.0 / a if not a.empty else pd.Series(dtype=float))

    leg1 = usd_leg(from_ccy, to_usd=True)
    leg2 = usd_leg(to_ccy, to_usd=False)
    ok1 = from_ccy == "USD" or not leg1.empty
    ok2 = to_ccy == "USD" or not leg2.empty
    if ok1 and ok2:
        if from_ccy == "USD":
            return leg2, f"USD{to_ccy} (USD leg)"
        if to_ccy == "USD":
            return leg1, f"{from_ccy}USD (USD leg)"
        joined = pd.concat([leg1, leg2], axis=1).sort_index().ffill().dropna()
        if not joined.empty:
            return joined.iloc[:, 0] * joined.iloc[:, 1], f"{from_ccy}→USD→{to_ccy} cross"

    if from_ccy in OFFLINE_USD_RATES and to_ccy in OFFLINE_USD_RATES:
        rate = OFFLINE_USD_RATES[to_ccy] / OFFLINE_USD_RATES[from_ccy]
        idx = pd.date_range(end=pd.Timestamp.today().normalize(), periods=2, freq="D")
        return pd.Series([rate, rate], index=idx), "offline approximate rate"

    return pd.Series(dtype=float), "unavailable"


def latest_fx(from_ccy: str, to_ccy: str) -> tuple[float, str]:
    """Most recent FX rate and how it was obtained."""
    s, method = fx_series(from_ccy, to_ccy)
    if method == "same":
        return 1.0, "same currency"
    if s.empty:
        return float("nan"), method
    return float(s.iloc[-1]), method


def convert_history(df: pd.DataFrame, from_ccy: str, to_ccy: str) -> pd.DataFrame:
    """
    Convert an OHLC frame into the display currency using the FX rate of each day
    (forward-filled across holidays), so returns are true display-currency returns.
    """
    if df.empty:
        return df
    s, method = fx_series(from_ccy, to_ccy)
    if method == "same":
        return df
    if s.empty:
        return pd.DataFrame()
    fx = s.reindex(df.index.union(s.index)).sort_index().ffill().bfill().reindex(df.index)
    out = df.copy()
    for col in ["Open", "High", "Low", "Close"]:
        if col in out.columns:
            out[col] = out[col] * fx
    return out


@st.cache_data(ttl=300, show_spinner=False)
def get_converted(ticker: str, native: str, display: str) -> pd.DataFrame:
    """5 years of daily data for `ticker`, converted to the display currency."""
    raw = fetch_history(ticker, "5y")
    if raw.empty:
        return raw
    return convert_history(raw, native, display)


# --------------------------------------------------------------------------- #
# 4. Statistics
# --------------------------------------------------------------------------- #
def period_start(period: str, last_date: pd.Timestamp) -> pd.Timestamp:
    if period == "YTD":
        return pd.Timestamp(year=last_date.year, month=1, day=1)
    days = PERIODS.get(period, 365)
    return last_date - pd.Timedelta(days=days)


def slice_period(df: pd.DataFrame, period: str) -> pd.DataFrame:
    if df.empty:
        return df
    start = period_start(period, df.index[-1])
    out = df[df.index >= start]
    return out if len(out) >= 2 else df.tail(2)


def rsi(close: pd.Series, window: int = 14) -> pd.Series:
    """Wilder's RSI."""
    delta = close.diff()
    gain = delta.clip(lower=0).ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    loss = (-delta.clip(upper=0)).ewm(alpha=1 / window, adjust=False, min_periods=window).mean()
    rs = gain / loss.replace(0, np.nan)
    out = 100 - 100 / (1 + rs)
    return out.fillna(100.0).where(loss.notna(), np.nan)


def max_drawdown(close: pd.Series) -> float:
    if close.empty:
        return float("nan")
    peak = close.cummax()
    return float((close / peak - 1).min())


def pct_change_over(close: pd.Series, days: int) -> float:
    """Return between the last close and the close `days` calendar days earlier."""
    if len(close) < 2:
        return float("nan")
    target = close.index[-1] - pd.Timedelta(days=days)
    base = close[close.index <= target]
    if base.empty:
        return float("nan")
    return float(close.iloc[-1] / base.iloc[-1] - 1)


def compute_stats(full: pd.DataFrame, period: str) -> dict:
    """Headline risk/return numbers for one asset (already in display currency)."""
    if full.empty or len(full) < 2:
        return {}
    close = full["Close"]
    window = slice_period(full, period)["Close"]
    rets = window.pct_change().dropna()
    vol = float(rets.std() * math.sqrt(TRADING_DAYS)) if len(rets) > 1 else float("nan")
    ann_ret = float(rets.mean() * TRADING_DAYS) if len(rets) > 1 else float("nan")
    return {
        "price": float(close.iloc[-1]),
        "prev": float(close.iloc[-2]),
        "chg_1d": float(close.iloc[-1] / close.iloc[-2] - 1),
        "chg_1m": pct_change_over(close, 30),
        "chg_period": float(window.iloc[-1] / window.iloc[0] - 1),
        "vol": vol,
        "ret_vol": ann_ret / vol if vol and not math.isnan(vol) and vol > 0 else float("nan"),
        "max_dd": max_drawdown(window),
        "last_date": close.index[-1],
        "high_52w": float(close[close.index >= close.index[-1] - pd.Timedelta(days=365)].max()),
        "low_52w": float(close[close.index >= close.index[-1] - pd.Timedelta(days=365)].min()),
    }


# --------------------------------------------------------------------------- #
# 5. 0-100 Performance Health Score
# --------------------------------------------------------------------------- #
def _lin(x: float, x0: float, x1: float, pts: float) -> float:
    """Linear scale: x0 -> 0 pts, x1 -> pts (clamped). Works for x0 > x1 too."""
    if x is None or math.isnan(x):
        return 0.0
    t = (x - x0) / (x1 - x0)
    return float(max(0.0, min(1.0, t)) * pts)


def _rsi_points(r: float) -> tuple[float, str]:
    if math.isnan(r):
        return 0.0, "RSI unavailable"
    if 50 <= r <= 70:
        return 20.0, "healthy bullish momentum (50–70)"
    if 70 < r <= 80:
        return 14.0, "strong but stretched (70–80)"
    if r > 80:
        return 6.0, "extremely overbought (>80), penalised"
    if 40 <= r < 50:
        return 12.0, "neutral, slightly soft (40–50)"
    if 30 <= r < 40:
        return 6.0, "weak momentum (30–40)"
    return 2.0, "breakdown territory (<30), penalised"


def health_score(full: pd.DataFrame, period: str) -> dict:
    """
    Transparent 0-100 score.

    Trend Structure (35)          Momentum (35)                  Risk Stability (30)
      Price > 50-DMA      10        14-day RSI band       20       Annual vol  15  (≤15% full, ≥60% zero)
      Price > 200-DMA     10        Period return         15       Max DD      15  (≥-5% full, ≤-40% zero)
      50-DMA > 200-DMA    10          (-10% → 0, +30% → 15)
      50-DMA rising (20d)  5
    """
    if full.empty or len(full) < 20:
        return {"score": float("nan"), "components": [], "label": "Insufficient data"}

    close = full["Close"]
    price = float(close.iloc[-1])
    sma50 = close.rolling(50).mean()
    sma200 = close.rolling(200).mean()
    s50 = float(sma50.iloc[-1]) if not math.isnan(sma50.iloc[-1]) else float("nan")
    s200 = float(sma200.iloc[-1]) if not math.isnan(sma200.iloc[-1]) else float("nan")
    s50_prev = float(sma50.iloc[-21]) if len(sma50) > 21 and not math.isnan(sma50.iloc[-21]) else float("nan")

    comps = []

    def add(group, name, value, pts, max_pts, note):
        comps.append({"Pillar": group, "Check": name, "Value": value,
                      "Points": round(pts, 1), "Max": max_pts, "Reading": note})

    # Trend ---------------------------------------------------------------
    ok = not math.isnan(s50) and price > s50
    add("Trend Structure", "Price vs 50-day SMA", f"{price:,.2f} vs {s50:,.2f}" if not math.isnan(s50) else "n/a",
        10 if ok else 0, 10, "above → uptrend" if ok else "below / unavailable")
    ok = not math.isnan(s200) and price > s200
    add("Trend Structure", "Price vs 200-day SMA", f"{price:,.2f} vs {s200:,.2f}" if not math.isnan(s200) else "n/a",
        10 if ok else 0, 10, "above → long-term uptrend" if ok else "below / unavailable")
    ok = not (math.isnan(s50) or math.isnan(s200)) and s50 > s200
    add("Trend Structure", "Golden Cross (50 > 200 SMA)", "yes" if ok else "no",
        10 if ok else 0, 10, "golden-cross regime" if ok else "death-cross / unavailable")
    ok = not (math.isnan(s50) or math.isnan(s50_prev)) and s50 > s50_prev
    add("Trend Structure", "50-day SMA slope (20 sessions)", "rising" if ok else "flat/falling",
        5 if ok else 0, 5, "trend accelerating" if ok else "trend losing steam")

    # Momentum ------------------------------------------------------------
    r = float(rsi(close).iloc[-1])
    pts, note = _rsi_points(r)
    add("Momentum", "14-day RSI", f"{r:.1f}" if not math.isnan(r) else "n/a", pts, 20, note)
    window = slice_period(full, period)["Close"]
    pret = float(window.iloc[-1] / window.iloc[0] - 1)
    add("Momentum", f"{period} return", f"{pret*100:+.2f}%", _lin(pret, -0.10, 0.30, 15), 15,
        "-10% → 0 pts, +30% → 15 pts (linear)")

    # Risk ------------------------------------------------------------------
    rets = window.pct_change().dropna()
    vol = float(rets.std() * math.sqrt(TRADING_DAYS)) if len(rets) > 1 else float("nan")
    add("Risk Stability", "Annualised volatility", f"{vol*100:.1f}%" if not math.isnan(vol) else "n/a",
        _lin(vol, 0.60, 0.15, 15), 15, "≤15% → 15 pts, ≥60% → 0 pts")
    dd = max_drawdown(window)
    add("Risk Stability", "Maximum drawdown", f"{dd*100:.1f}%", _lin(dd, -0.40, -0.05, 15), 15,
        "≥-5% → 15 pts, ≤-40% → 0 pts")

    score = sum(c["Points"] for c in comps)
    return {"score": round(score, 1), "components": comps, "label": score_label(score),
            "rsi": r, "sma50": s50, "sma200": s200}


def score_label(score: float) -> str:
    if score is None or math.isnan(score):
        return "⚪ Insufficient data"
    if score >= 75:
        return "🟢 Strong Outperformer"
    if score >= 50:
        return "🟡 Neutral / Consolidating"
    return "🔴 Weak / High Risk"


def score_color(score: float) -> str:
    if score is None or math.isnan(score):
        return "#64748B"
    if score >= 75:
        return "#10B981"
    if score >= 50:
        return "#F59E0B"
    return "#EF4444"


# --------------------------------------------------------------------------- #
# 6. Fundamentals & formatting
# --------------------------------------------------------------------------- #
def fundamentals(ticker: str, asset_type: str, native: str, display: str) -> dict:
    """P/E, ROE, D/E and market cap (converted). 'N/A' for indices or missing data."""
    na = {"P/E (TTM)": "N/A", "ROE": "N/A", "Debt / Equity": "N/A", "Market Cap": "N/A"}
    if asset_type == "Index":
        return na
    info = fetch_info(ticker)
    if not info:
        return na
    out = dict(na)
    pe = info.get("trailingPE")
    if isinstance(pe, (int, float)) and not math.isnan(pe):
        out["P/E (TTM)"] = f"{pe:,.1f}x"
    roe = info.get("returnOnEquity")
    if isinstance(roe, (int, float)) and not math.isnan(roe):
        out["ROE"] = f"{roe*100:.1f}%"
    de = info.get("debtToEquity")
    if isinstance(de, (int, float)) and not math.isnan(de):
        out["Debt / Equity"] = f"{de/100:.2f}x"  # Yahoo reports D/E in percent
    mcap = info.get("marketCap")
    if isinstance(mcap, (int, float)) and mcap > 0:
        cap_ccy = str(info.get("currency") or native)
        if cap_ccy in ("GBp", "GBX"):  # London quotes in pence
            mcap, cap_ccy = mcap / 100.0, "GBP"
        rate, _ = latest_fx(cap_ccy.upper(), display)
        if not math.isnan(rate):
            out["Market Cap"] = fmt_big(mcap * rate, display)
    return out


def fmt_big(value: float, ccy: str) -> str:
    """Human-friendly large numbers: Indian style (Cr / L Cr) for INR, K/M/B/T otherwise."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    sym = currency_symbol(ccy)
    if ccy == "INR":
        cr = value / 1e7
        if cr >= 1e5:
            return f"{sym}{cr/1e5:,.2f} L Cr"
        return f"{sym}{cr:,.0f} Cr"
    for unit, div in (("T", 1e12), ("B", 1e9), ("M", 1e6), ("K", 1e3)):
        if abs(value) >= div:
            return f"{sym}{value/div:,.2f}{unit}"
    return f"{sym}{value:,.2f}"


def fmt_price(value: float, ccy: str) -> str:
    if value is None or math.isnan(value):
        return "N/A"
    sym = currency_symbol(ccy)
    decimals = 0 if ccy in ("JPY", "KRW") and value > 100 else 2
    return f"{sym}{value:,.{decimals}f}"


def fmt_pct(value: float, plus: bool = True) -> str:
    if value is None or math.isnan(value):
        return "N/A"
    return f"{value*100:+.2f}%" if plus else f"{value*100:.2f}%"


# --------------------------------------------------------------------------- #
# 7. Market session clock (honest "live" indicator)
# --------------------------------------------------------------------------- #
SESSIONS = [
    # name, IANA zone, open (h, m), close (h, m)
    ("NSE Mumbai", "Asia/Kolkata", (9, 15), (15, 30)),
    ("Tokyo", "Asia/Tokyo", (9, 0), (15, 30)),
    ("Hong Kong", "Asia/Hong_Kong", (9, 30), (16, 0)),
    ("Frankfurt", "Europe/Berlin", (9, 0), (17, 30)),
    ("London", "Europe/London", (8, 0), (16, 30)),
    ("New York", "America/New_York", (9, 30), (16, 0)),
]


def market_sessions() -> list[dict]:
    """Open/closed status of major exchanges (weekday hours, holidays not modelled)."""
    from zoneinfo import ZoneInfo

    out = []
    for name, tz, (oh, om), (ch, cm) in SESSIONS:
        try:
            now = datetime.now(ZoneInfo(tz))
        except Exception:
            continue
        o = now.replace(hour=oh, minute=om, second=0, microsecond=0)
        c = now.replace(hour=ch, minute=cm, second=0, microsecond=0)
        is_open = now.weekday() < 5 and o <= now < c
        out.append({"name": name, "open": is_open, "local": now.strftime("%H:%M"),
                    "tz": now.strftime("%Z")})
    return out


# --------------------------------------------------------------------------- #
# 8. Flags, countries and benchmarks
# --------------------------------------------------------------------------- #
COUNTRY_NAMES = {"IN": "India", "US": "United States", "GB": "United Kingdom", "JP": "Japan",
                 "DE": "Germany", "HK": "Hong Kong"}

# Home-market benchmark used for beta (equities). Indices are measured against the S&P 500.
HOME_BENCHMARK = {"IN": "NIFTY 50", "US": "S&P 500", "GB": "FTSE 100", "JP": "Nikkei 225",
                  "DE": "DAX", "HK": "Hang Seng"}


def flag_code(flag: str) -> str:
    """'🇮🇳' -> 'IN'. Returns '' for anything that is not a two-letter flag emoji."""
    if not flag or len(flag) != 2:
        return ""
    try:
        code = "".join(chr(ord(ch) - 127397) for ch in flag)
    except ValueError:
        return ""
    return code if code.isalpha() and code.isupper() else ""


def flag_img(flag: str, size: int = 14) -> str:
    """Flag as a small image. Windows browsers don't draw flag emoji (they show 'IN', 'US'), images always work."""
    code = flag_code(flag)
    if not code:
        return "⭐"
    return (f'<img src="https://flagcdn.com/h20/{code.lower()}.png" alt="{code}" '
            f'style="height:{size}px;width:auto;border-radius:2px;vertical-align:-2px;margin-right:4px">')


def country_of(meta: dict) -> str:
    code = flag_code(meta.get("flag", ""))
    return COUNTRY_NAMES.get(code, code or "Other")


def benchmark_for(name: str, meta: dict) -> str:
    if meta.get("type") == "Index":
        return "S&P 500"
    return HOME_BENCHMARK.get(flag_code(meta.get("flag", "")), "S&P 500")


# --------------------------------------------------------------------------- #
# 9. Bank-style risk metrics
# --------------------------------------------------------------------------- #
def risk_metrics(full: pd.DataFrame, bench_full: pd.DataFrame | None, period: str) -> dict:
    """Historical 1-day VaR / CVaR (95%), beta vs a benchmark and the Sortino ratio, over the lookback window."""
    out = {"var95": float("nan"), "cvar95": float("nan"), "beta": float("nan"), "sortino": float("nan")}
    if full is None or full.empty:
        return out
    rets = slice_period(full, period)["Close"].pct_change().dropna()
    if len(rets) < 20:
        return out
    q = float(np.quantile(rets, 0.05))
    out["var95"] = -q                                   # loss not exceeded on 95% of days
    tail = rets[rets <= q]
    out["cvar95"] = -float(tail.mean()) if len(tail) else float("nan")
    downside = np.sqrt(np.mean(np.minimum(rets.values, 0.0) ** 2)) * math.sqrt(TRADING_DAYS)
    ann_ret = float(rets.mean() * TRADING_DAYS)
    out["sortino"] = ann_ret / downside if downside > 0 else float("nan")
    if bench_full is not None and not bench_full.empty:
        # Weekly returns: markets in different time zones close at different moments, so same-day returns
        # understate co-movement. Weekly (Friday-to-Friday) returns fix that; fall back to daily for short windows.
        a_px = slice_period(full, period)["Close"]
        b_px = slice_period(bench_full, period)["Close"]
        both = pd.concat([a_px, b_px], axis=1).sort_index().ffill().dropna()
        wk = both.resample("W-FRI").last().pct_change().dropna()
        if len(wk) < 20:
            wk = both.pct_change().dropna()
        if len(wk) >= 10 and wk.iloc[:, 1].var() > 0:
            out["beta"] = float(wk.iloc[:, 0].cov(wk.iloc[:, 1]) / wk.iloc[:, 1].var())
    return out


def fmt_amount(value: float, ccy: str) -> str:
    """Money amounts of any size: ₹12,345 · ₹4.56 L · ₹1.23 Cr, or $12,345 · $4.56M."""
    if value is None or (isinstance(value, float) and math.isnan(value)):
        return "N/A"
    if ccy == "INR":
        sym, a = currency_symbol(ccy), abs(value)
        if a >= 1e7:
            return f"{sym}{value/1e7:,.2f} Cr"
        if a >= 1e5:
            return f"{sym}{value/1e5:,.2f} L"
        return f"{sym}{value:,.0f}"
    if abs(value) >= 1e6:
        return fmt_big(value, ccy)
    return f"{currency_symbol(ccy)}{value:,.0f}"


# --------------------------------------------------------------------------- #
# 10. Company financial statements (for auto-built case studies)
# --------------------------------------------------------------------------- #
def _row(df: pd.DataFrame, *names: str) -> pd.Series | None:
    for n in names:
        if df is not None and not df.empty and n in df.index:
            s = pd.to_numeric(df.loc[n], errors="coerce")
            if s.notna().any():
                return s
    return None


@st.cache_data(ttl=6 * 3600, show_spinner=False)
def fetch_financials(ticker: str) -> dict:
    """Last ~4 fiscal years of key lines from Yahoo's annual statements. Empty dict if unavailable."""
    try:
        t = yf.Ticker(ticker)
        inc, bal = t.income_stmt, t.balance_sheet
        try:
            info = t.info or {}
        except Exception:
            info = {}
    except Exception:
        return {}
    rev = _row(inc, "Total Revenue", "Operating Revenue")
    if rev is None:
        return {}
    lines = {
        "Revenue": rev,
        "Gross Profit": _row(inc, "Gross Profit"),
        "Operating Income": _row(inc, "Operating Income", "EBIT"),
        "EBITDA": _row(inc, "EBITDA", "Normalized EBITDA"),
        "Net Income": _row(inc, "Net Income", "Net Income Common Stockholders"),
        "Equity": _row(bal, "Stockholders Equity", "Common Stock Equity"),
        "Total Debt": _row(bal, "Total Debt"),
    }
    df = pd.DataFrame({k: v for k, v in lines.items() if v is not None}).sort_index()
    df = df[df["Revenue"].notna()].tail(4)
    if df.empty:
        return {}
    df.index = [f"FY{pd.Timestamp(i).year % 100:02d}" for i in df.index]
    ccy = str(info.get("financialCurrency") or info.get("currency") or "USD").upper()
    return {"table": df, "currency": ccy, "name": info.get("longName") or ticker,
            "sector": info.get("sector") or "", "industry": info.get("industry") or "",
            "summary": info.get("longBusinessSummary") or ""}
