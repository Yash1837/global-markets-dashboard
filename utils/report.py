"""
One-page PDF research note for any asset, built with fpdf2 (pure Python, free).

Core PDF fonts only cover Latin-1, so currency amounts are written with their
ISO code (e.g. "INR 4,765.80") instead of symbols like the rupee sign.
"""

from __future__ import annotations

import math
from datetime import datetime

import pandas as pd
from fpdf import FPDF

NAVY = (11, 17, 32)
SLATE = (100, 116, 139)
GREEN = (16, 185, 129)
RED = (239, 68, 68)
AMBER = (245, 158, 11)
BLUE = (56, 189, 248)


def _latin(text: str) -> str:
    """Make any string safe for the built-in Helvetica font."""
    repl = {"→": "->", "–": "-", "—": "-", "·": "-", "’": "'", "‘": "'", "“": '"', "”": '"', "×": "x", "√": "sqrt"}
    for a, b in repl.items():
        text = text.replace(a, b)
    return text.encode("latin-1", "replace").decode("latin-1").replace("?", "?")


def _money(v: float, ccy: str) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    dec = 0 if ccy in ("JPY", "KRW") and abs(v) > 100 else 2
    return f"{ccy} {v:,.{dec}f}"


def _pct(v: float, plus: bool = True) -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return f"{v*100:+.2f}%" if plus else f"{v*100:.2f}%"


def _num(v: float, fmt: str = "{:.2f}") -> str:
    if v is None or (isinstance(v, float) and math.isnan(v)):
        return "N/A"
    return fmt.format(v)


def _score_rgb(score: float) -> tuple[int, int, int]:
    if score is None or math.isnan(score):
        return SLATE
    return GREEN if score >= 75 else AMBER if score >= 50 else RED


def build_report(name: str, meta: dict, stats: dict, score: dict, risk: dict, bench: str,
                 fundamentals: dict, view: pd.DataFrame, display_ccy: str, period: str) -> bytes:
    """Return the PDF as bytes."""
    pdf = FPDF(orientation="P", unit="mm", format="A4")
    pdf.set_auto_page_break(auto=True, margin=14)
    pdf.add_page()
    pdf.set_title(_latin(f"{name} - research note"))

    # Header band
    pdf.set_fill_color(*NAVY)
    pdf.rect(0, 0, 210, 30, "F")
    pdf.set_xy(12, 8)
    pdf.set_text_color(255, 255, 255)
    pdf.set_font("Helvetica", "B", 18)
    pdf.cell(0, 8, _latin(f"{name}  ({meta.get('ticker', '')})"))
    pdf.set_xy(12, 18)
    pdf.set_font("Helvetica", "", 9)
    pdf.set_text_color(180, 190, 205)
    pdf.cell(0, 5, _latin(f"Global Markets Terminal - research note - {meta.get('type', '')} - values in {display_ccy} - "
                          f"lookback {period} - generated {datetime.now():%d %b %Y %H:%M}"))
    pdf.set_text_color(15, 23, 42)
    pdf.set_y(36)

    # Key numbers
    def kv_row(pairs: list[tuple[str, str]]) -> None:
        w = 186 / len(pairs)
        y = pdf.get_y()
        for i, (k, v) in enumerate(pairs):
            x = 12 + i * w
            pdf.set_draw_color(220, 226, 234)
            pdf.rect(x, y, w - 2, 16)
            pdf.set_xy(x + 2, y + 2)
            pdf.set_font("Helvetica", "", 7.5)
            pdf.set_text_color(*SLATE)
            pdf.cell(w - 6, 4, _latin(k))
            pdf.set_xy(x + 2, y + 7)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(15, 23, 42)
            pdf.cell(w - 6, 6, _latin(v))
        pdf.set_y(y + 19)

    kv_row([("Last close", _money(stats.get("price"), display_ccy)), ("1-day", _pct(stats.get("chg_1d"))),
            ("1-month", _pct(stats.get("chg_1m"))), (f"{period} return", _pct(stats.get("chg_period")))])
    kv_row([("Annual volatility", _pct(stats.get("vol"), False)), ("Max drawdown", _pct(stats.get("max_dd"), False)),
            ("52-week low", _money(stats.get("low_52w"), display_ccy)),
            ("52-week high", _money(stats.get("high_52w"), display_ccy))])

    # Price chart (drawn with lines, no image libraries needed)
    closes = view["Close"].dropna() if view is not None and not view.empty else pd.Series(dtype=float)
    if len(closes) >= 2:
        pdf.set_font("Helvetica", "B", 10)
        pdf.cell(0, 6, _latin(f"Price over {period} ({display_ccy})"), new_x="LMARGIN", new_y="NEXT")
        x0, y0, w, h = 14, pdf.get_y() + 1, 182, 52
        pdf.set_draw_color(226, 232, 240)
        pdf.rect(x0, y0, w, h)
        s = closes.iloc[:: max(1, len(closes) // 180)]
        lo, hi = float(s.min()), float(s.max())
        span = (hi - lo) or 1.0
        pts = [(x0 + 2 + (w - 4) * i / (len(s) - 1), y0 + h - 3 - (h - 6) * (float(v) - lo) / span)
               for i, v in enumerate(s.values)]
        up = float(s.iloc[-1]) >= float(s.iloc[0])
        pdf.set_draw_color(*(GREEN if up else RED))
        pdf.set_line_width(0.5)
        pdf.polyline(pts)
        pdf.set_line_width(0.2)
        pdf.set_font("Helvetica", "", 7)
        pdf.set_text_color(*SLATE)
        pdf.set_xy(x0 + 1, y0 + 1)
        pdf.cell(40, 3, _latin(_money(hi, display_ccy)))
        pdf.set_xy(x0 + 1, y0 + h - 4)
        pdf.cell(40, 3, _latin(_money(lo, display_ccy)))
        pdf.set_xy(x0 + w - 60, y0 + h + 1)
        pdf.cell(60, 3, _latin(f"{s.index[0]:%d %b %Y} -> {s.index[-1]:%d %b %Y}"), align="R")
        pdf.set_text_color(15, 23, 42)
        pdf.set_y(y0 + h + 6)

    # Health score
    sc = score.get("score", float("nan"))
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Performance Health Score", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(*_score_rgb(sc))
    pdf.cell(32, 10, _num(sc, "{:.0f}") + " / 100")
    pdf.set_font("Helvetica", "B", 11)
    pdf.cell(0, 10, _latin(score.get("label", "")), new_x="LMARGIN", new_y="NEXT")
    pdf.set_text_color(15, 23, 42)
    comps = score.get("components") or []
    if comps:
        pdf.set_font("Helvetica", "", 8)
        with pdf.table(col_widths=(30, 110, 22, 22), text_align=("LEFT", "LEFT", "RIGHT", "RIGHT"),
                       line_height=5, first_row_as_headings=True) as t:
            t.row(["Pillar", "Check", "Points", "Max"])
            for c in comps:
                t.row([_latin(str(c.get("Pillar", ""))), _latin(str(c.get("Check", c.get("Metric", "")))),
                       _num(float(c.get("Points", float("nan"))), "{:.1f}"), _num(float(c.get("Max", float("nan"))), "{:.0f}")])
        pdf.ln(3)

    # Risk + fundamentals side by side as one table
    pdf.set_font("Helvetica", "B", 10)
    pdf.cell(0, 6, "Risk metrics and fundamentals", new_x="LMARGIN", new_y="NEXT")
    pdf.set_font("Helvetica", "", 8.5)
    risk_rows = [
        ("1-day VaR (95%, historical)", _pct(risk.get("var95"), False)),
        ("1-day CVaR / expected shortfall (95%)", _pct(risk.get("cvar95"), False)),
        (f"Beta vs {bench}", _num(risk.get("beta"))),
        ("Sortino ratio (0% target)", _num(risk.get("sortino"))),
        ("Return / volatility", _num(stats.get("ret_vol"))),
    ]
    fund_rows = [(k, str(v)) for k, v in fundamentals.items()]
    while len(fund_rows) < len(risk_rows):
        fund_rows.append(("", ""))
    with pdf.table(col_widths=(62, 30, 62, 32), text_align=("LEFT", "RIGHT", "LEFT", "RIGHT"),
                   line_height=5.5, first_row_as_headings=True) as t:
        t.row(["Risk metric", "Value", "Fundamental", "Value"])
        for (a, b), (c, d) in zip(risk_rows, fund_rows):
            t.row([_latin(a), _latin(b), _latin(c), _latin(d.replace("₹", "INR ").replace("$", "USD "))])
    pdf.ln(4)

    # Disclaimer
    pdf.set_font("Helvetica", "I", 7)
    pdf.set_text_color(*SLATE)
    pdf.multi_cell(0, 3.6, _latin(
        "Educational project, not investment advice. Not registered with SEBI as an Investment Adviser or Research "
        "Analyst. Data from Yahoo Finance may be delayed or inaccurate. The Health Score summarises past price behaviour "
        "and does not predict future returns. VaR is based on historical daily returns over the lookback window."))
    return bytes(pdf.output())
