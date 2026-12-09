"""
news_fetcher.py
---------------
Pulls headlines from Google News RSS (free, no API key) for a company and date
range, then keeps ONLY articles from a whitelist of trusted financial publications.

Google News caps each RSS response at ~100 items, so long ranges are split into
~quarterly windows and merged, which gives far better coverage of a full year.
"""

from __future__ import annotations

import html
import re
import urllib.parse
import urllib.request
import xml.etree.ElementTree as ET
from datetime import date, timedelta
from email.utils import parsedate_to_datetime

import pandas as pd
import streamlit as st

# Publication -> (name fragments, domain fragments) used for matching.
# Order matters: NDTV Profit is checked before Bloomberg because its old name was BloombergQuint.
TRUSTED_SOURCES: dict[str, tuple[tuple[str, ...], tuple[str, ...]]] = {
    "NDTV Profit": (("ndtv profit", "bq prime", "bloombergquint"), ("ndtvprofit.com", "bqprime.com")),
    "Reuters": (("reuters",), ("reuters.com",)),
    "Bloomberg": (("bloomberg",), ("bloomberg.com",)),
    "Financial Times": (("financial times",), ("ft.com",)),
    "The Wall Street Journal": (("wall street journal", "wsj"), ("wsj.com",)),
    "CNBC": (("cnbc",), ("cnbc.com", "cnbctv18.com")),
    "The Economic Times": (("economic times",), ("economictimes.indiatimes.com",)),
    "Mint": (("livemint",), ("livemint.com",)),
    "Business Standard": (("business standard",), ("business-standard.com",)),
    "Moneycontrol": (("moneycontrol",), ("moneycontrol.com",)),
    "Financial Express": (("financial express",), ("financialexpress.com",)),
}

# Badge colours for each publication (used by the UI).
SOURCE_COLORS = {
    "Reuters": "#FF8000", "Bloomberg": "#A78BFA", "Financial Times": "#FCD0B1",
    "The Wall Street Journal": "#E2E8F0", "CNBC": "#38BDF8", "The Economic Times": "#F87171",
    "Mint": "#FB923C", "Business Standard": "#60A5FA", "Moneycontrol": "#34D399",
    "NDTV Profit": "#F472B6", "Financial Express": "#FACC15",
}

USER_AGENT = "Mozilla/5.0 (compatible; MarketsTerminal/1.0; educational project)"


def match_trusted(source_name: str, source_url: str) -> str | None:
    """Return the canonical trusted publication name, or None if not whitelisted."""
    name = (source_name or "").strip().lower()
    url = (source_url or "").lower()
    if name == "mint":  # exact match so we don't catch unrelated words containing 'mint'
        return "Mint"
    for canonical, (names, domains) in TRUSTED_SOURCES.items():
        if any(n in name for n in names) or any(d in url for d in domains):
            return canonical
    return None


def build_rss_url(company: str, start: date, end: date) -> str:
    """Google News search RSS for an exact-phrase company query within [start, end)."""
    query = f'"{company}" after:{start.isoformat()} before:{end.isoformat()}'
    return ("https://news.google.com/rss/search?q=" + urllib.parse.quote_plus(query)
            + "&hl=en-IN&gl=IN&ceid=IN:en")


def _parse_rss(xml_bytes: bytes) -> list[dict]:
    rows = []
    root = ET.fromstring(xml_bytes)
    for item in root.iter("item"):
        title = html.unescape(item.findtext("title") or "").strip()
        link = (item.findtext("link") or "").strip()
        pub = item.findtext("pubDate") or ""
        src_el = item.find("source")
        src_name = (src_el.text or "").strip() if src_el is not None else ""
        src_url = src_el.get("url", "") if src_el is not None else ""
        # Google appends " - Publisher" to titles; strip it for a cleaner headline.
        if src_name and title.endswith(f" - {src_name}"):
            title = title[: -len(f" - {src_name}")].strip()
        try:
            published = parsedate_to_datetime(pub)
            published = published.replace(tzinfo=None)
        except Exception:
            published = None
        rows.append({"title": title, "link": link, "published": published,
                     "source": src_name, "source_url": src_url})
    return rows


@st.cache_data(ttl=300, show_spinner=False)
def _fetch_window(company: str, start: date, end: date) -> list[dict]:
    """One RSS request. Returns [] on timeout, HTTP error or bad XML."""
    try:
        req = urllib.request.Request(build_rss_url(company, start, end), headers={"User-Agent": USER_AGENT})
        with urllib.request.urlopen(req, timeout=10) as resp:
            return _parse_rss(resp.read())
    except Exception:
        return []


def _windows(start: date, end: date, max_days: int = 92, max_windows: int = 8) -> list[tuple[date, date]]:
    """Split [start, end] into chunks of at most `max_days`, capped to `max_windows` requests."""
    total = (end - start).days + 1
    step = max(max_days, -(-total // max_windows))  # ceil division
    out, cur = [], start
    while cur <= end:
        nxt = min(cur + timedelta(days=step), end + timedelta(days=1))
        out.append((cur, nxt))
        cur = nxt
    return out


@st.cache_data(ttl=300, show_spinner=False)
def fetch_trusted_news(company: str, start: date, end: date) -> tuple[pd.DataFrame, int]:
    """
    Trusted-publication headlines for `company` between start and end (inclusive).
    Returns (dataframe, total_raw_items_seen) so the UI can show the filter ratio.
    """
    raw: list[dict] = []
    for a, b in _windows(start, end):
        raw.extend(_fetch_window(company, a, b))

    cols = ["Date", "Publication", "Headline", "Link"]
    if not raw:
        return pd.DataFrame(columns=cols), 0

    df = pd.DataFrame(raw)
    df["Publication"] = [match_trusted(n, u) for n, u in zip(df["source"], df["source_url"])]
    df = df.dropna(subset=["Publication", "published"])
    if df.empty:
        return pd.DataFrame(columns=cols), len(raw)

    df["Date"] = pd.to_datetime(df["published"]).dt.normalize()
    df = df[(df["Date"] >= pd.Timestamp(start)) & (df["Date"] <= pd.Timestamp(end))]
    df["key"] = df["title"].str.lower().str.replace(r"[^a-z0-9 ]", "", regex=True).str.slice(0, 80)
    df = df.drop_duplicates(subset="key").sort_values("Date", ascending=False)
    df = df.rename(columns={"title": "Headline", "link": "Link"})[cols].reset_index(drop=True)
    return df, len(raw)


def clean_text(s: str) -> str:
    """Escape a headline for safe use inside HTML cards."""
    return html.escape(re.sub(r"\s+", " ", s or "").strip())
