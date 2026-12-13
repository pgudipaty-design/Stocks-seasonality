"""Ticker form, overview, data table and optional AI report."""

import logging

import pandas as pd
import streamlit as st

from utils.config import MODEL
from utils.data_processing import fetch, ticker
from utils.llm_agent import insights


def normalize() -> None:
    st.session_state.symbol = st.session_state.symbol.strip().upper()


def selection(year: int) -> None:
    state = st.session_state
    with st.form("selection"):
        field, action = st.columns([4, 1], vertical_alignment="bottom")
        field.text_input("Stock ticker", "AAPL", key="symbol", max_chars=32)
        if action.form_submit_button(
            "Analyze Stock", type="primary", width="stretch", on_click=normalize
        ):
            state.analysis = None
            state.report = None
            try:
                symbol = ticker(state.symbol)
                with st.spinner(f"Loading {symbol} from Yahoo Finance…"):
                    state.analysis = fetch(symbol, year)
            except ValueError as exc:
                st.error(str(exc))
            except Exception as exc:
                logging.warning("Market request failed (%s)", type(exc).__name__)
                st.error("Market data unavailable. Retry later.")


def market_cap(value: float | None) -> str:
    if not value:
        return "Unavailable"
    for scale, suffix in [(1e12, "T"), (1e9, "B"), (1e6, "M")]:
        if value >= scale:
            return f"{value / scale:.2f}{suffix}"
    return f"{value:,.0f}"


def shade(v: float) -> str:
    if pd.isna(v):
        return ""
    return "background-color: " + (
        "rgba(16,185,129,.23)"
        if v > 0
        else "rgba(239,68,68,.21)"
        if v < 0
        else "rgba(140,150,165,.18)"
    )


def table(d: dict) -> None:
    st.subheader("Monthly seasonality")
    r = d["returns"].rename(columns=str)
    s = d["stats"]
    columns = [
        "Average",
        "Median",
        "Volatility",
        "Win rate",
        "Valid",
        "High",
        "Low",
        "Positive",
        "Negative",
        "Flat",
    ]
    frame = r.join(s[columns])
    signed = [*r.columns, "Average", "Median", "High", "Low"]
    formats = {k: "{:.2f}%" for k in signed + ["Volatility", "Win rate"]}
    styled = frame.style.format(formats, na_rep="—").map(shade, subset=signed)
    st.dataframe(styled, width="stretch", height=460)
    st.caption(
        "Green indicates gains, red indicates losses and — indicates missing data. Volatility uses sample standard deviation. Win rate counts positive months among valid observations."
    )


def ai(d: dict) -> None:
    state = st.session_state
    with st.container(border=True):
        st.subheader("AI seasonality insights")
        st.caption(
            "OpenRouter ranks historical evidence calculated locally. A new report may incur API charges."
        )
        if st.button("Generate AI Insights", icon=":material/auto_awesome:"):
            try:
                with st.spinner("Checking model availability and generating insights…"):
                    state.report = insights(d, state.reports)
            except ValueError as exc:
                state.report = None
                st.error(str(exc))
        result = state.get("report")
        if result:
            st.markdown(result["report"])
        with st.expander("AI model and request usage"):
            st.text(f"Configured model · {MODEL}")
            if result:
                st.text(f"Response model · {result['model']}")
                for key, value in result["usage"].items():
                    label = (
                        "Reported cost (USD)"
                        if key == "cost"
                        else key.replace("_", " ").capitalize()
                    )
                    st.text(
                        f"{label} · {value if value is not None else 'Unavailable'}"
                    )


def dashboard(d: dict) -> None:
    s, o = d["stats"], d["summary"]
    st.subheader("Stock overview")
    price = f"{d['price']:,.2f}" if d["price"] is not None else "Unavailable"
    for col, (label, value) in zip(
        st.columns(4),
        [
            ("Company", d["name"]),
            ("Ticker", d["symbol"]),
            (f"Latest price · {d['currency']}", price),
            (f"Market cap · {d['currency']}", market_cap(d["cap"])),
        ],
        strict=True,
    ):
        col.metric(label, value, border=True, width="stretch", help=str(value))
    st.caption(
        f"Latest market data · {d['asof']} · Yahoo Finance quotes may be delayed. The latest quote is separate from the historical sample."
    )
    for warning in d["warnings"]:
        st.warning(warning)
    best, worst = o["best"], o["worst"]
    for col, (label, value, delta) in zip(
        st.columns(4),
        [
            ("Mean monthly return", f"{o['average']:+.2f}%", None),
            ("Best average month", best, f"{s.at[best, 'Average']:+.2f}%"),
            ("Worst average month", worst, f"{s.at[worst, 'Average']:+.2f}%"),
            ("Historical win rate", f"{o['win']:.1f}%", None),
        ],
        strict=True,
    ):
        col.metric(label, value, delta, border=True)
    table(d)
    ai(d)
