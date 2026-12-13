"""Streamlit entry point."""

from datetime import date

import streamlit as st

from components.seasonality_chart_tab import charts
from components.stock_analysis_tab import dashboard, selection

st.set_page_config(
    page_title="Stock Seasonality Analyzer", page_icon="📈", layout="wide"
)
state = st.session_state
state.setdefault("analysis", None)
state.setdefault("reports", {})
year = date.today().year - 1
if state.analysis is not None and state.analysis["returns"].columns[-1] != year:
    state.analysis = None

st.caption("MARKET RESEARCH   /   EQUITIES")
st.title("Stock Seasonality Analyzer")
st.markdown(
    f"**January {year - 3} – December {year}**  ·  Four completed calendar years  ·  Adjusted monthly returns"
)
analysis, visual = st.tabs(
    ["Stock Selection & AI Analysis", "Seasonality Visualization"]
)
with analysis:
    selection(year)
    if state.analysis is not None:
        dashboard(state.analysis)
    else:
        st.info(
            "Choose a ticker and select Analyze Stock to explore monthly returns and generate optional AI insights."
        )
with visual:
    if state.analysis is not None:
        charts(state.analysis)
    else:
        st.info(
            "Analyze a stock in the first tab to unlock five interactive charts and CSV downloads."
        )
st.divider()
st.caption(
    "This application provides historical stock seasonality analysis for educational and informational purposes only. Past performance does not guarantee future results. A four-year historical sample is statistically limited. AI-generated insights should not be considered financial or investment advice."
)
