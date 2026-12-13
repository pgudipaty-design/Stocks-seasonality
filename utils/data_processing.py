"""Fetch daily adjusted history separately from the latest Yahoo quote."""

import logging
import re
from datetime import date

import numpy as np
import pandas as pd
import streamlit as st
import yfinance as yf

from .config import MARKET_TTL
from .portfolio_math import cumulative, monthly_returns, overview, statistics

log = logging.getLogger(__name__)


def ticker(raw: str) -> str:
    symbol = raw.strip().upper()
    if not re.fullmatch(r"\^?[A-Z0-9]+(?:[.=-][A-Z0-9]+)*", symbol) or len(symbol) > 20:
        raise ValueError("Enter a valid Yahoo symbol such as AAPL, BRK-B or 7203.T.")
    return symbol


def bounds(end_year: int) -> tuple[date, date]:
    return date(end_year - 4, 12, 1), date(end_year + 1, 1, 1)


def month_ends(history: pd.DataFrame) -> pd.Series:
    """Group in exchange-local time, retaining the last valid close."""
    if history.empty or "Adj Close" not in history:
        raise ValueError(
            "No adjusted prices available. Check the ticker or retry later."
        )
    prices = pd.to_numeric(history["Adj Close"], errors="coerce").sort_index()
    prices = prices[np.isfinite(prices) & (prices > 0)]
    return prices.groupby(prices.index.tz_localize(None).to_period("M")).last()


def analyze(history: pd.DataFrame, end_year: int) -> dict:
    r = monthly_returns(month_ends(history), end_year)
    summary = overview(r)
    warnings = []
    if summary["count"] < 48:
        warnings.append(
            f"Only {summary['count']} of 48 returns available. Gaps are excluded from statistics and stop that year's cumulative series."
        )
    return dict(
        returns=r,
        stats=statistics(r),
        index=cumulative(r),
        summary=summary,
        warnings=warnings,
    )


def quote(stock: yf.Ticker, symbol: str) -> dict:
    """Keep price and timestamp paired even when company metadata fails."""
    try:
        info = stock.info or {}
    except Exception:
        log.warning("Company metadata unavailable")
        info = {}
    price = info.get("regularMarketPrice")
    stamp = info.get("regularMarketTime")
    currency = info.get("currency", "")
    if price and stamp:
        asof = pd.Timestamp(stamp, unit="s", tz="UTC").strftime("%d %b %Y · %H:%M UTC")
    else:
        price = None
        asof = "Unavailable"
        try:
            bars = stock.history(
                period="5d", interval="1d", auto_adjust=False, timeout=12
            )["Close"].dropna()
            if not bars.empty:
                asof = bars.index[-1].strftime("%d %b %Y · daily bar")
                price = bars.iloc[-1]
        except Exception:
            log.warning("Recent price unavailable")
    return dict(
        symbol=symbol,
        name=info.get("longName") or info.get("shortName") or "Unavailable",
        price=price,
        asof=asof,
        currency=currency,
        cap=info.get("marketCap"),
    )


@st.cache_data(ttl=MARKET_TTL, show_spinner=False, max_entries=256)
def fetch(symbol: str, end_year: int) -> dict:
    symbol = ticker(symbol)
    start, end = bounds(end_year)
    try:
        stock = yf.Ticker(symbol)
        history = stock.history(
            start=start,
            end=end,
            interval="1d",
            auto_adjust=False,
            timeout=15,
            raise_errors=True,
        )
    except Exception as exc:
        log.warning("Yahoo history failure (%s)", type(exc).__name__)
        raise ValueError(
            "Yahoo Finance could not load history. Check the ticker, connection or rate limit and retry."
        ) from None
    result = analyze(history, end_year)
    return result | quote(stock, symbol)
