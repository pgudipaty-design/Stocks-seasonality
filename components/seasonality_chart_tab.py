"""Chart gallery and numeric CSV exports."""

import streamlit as st

from utils.chart_utils import bars, heatmap, lines


def charts(d: dict) -> None:
    symbol = d["symbol"]
    r, s, index = d["returns"], d["stats"], d["index"]
    st.subheader(f"{symbol} · Year-over-year monthly returns")
    average = st.checkbox("Show four-year average", value=True)
    config = {
        "displaylogo": False,
        "displayModeBar": True,
        "toImageButtonOptions": {"scale": 2},
    }
    st.plotly_chart(lines(r, symbol, average), config=config, width="stretch")
    for title, figure in [
        ("Average monthly return", bars(s)),
        ("Monthly returns heatmap", heatmap(r)),
        ("Historical win rate", bars(s, True)),
        ("Cumulative seasonal performance", lines(index, symbol, indexed=True)),
    ]:
        with st.container(border=True):
            st.subheader(title)
            if title.startswith("Historical"):
                st.caption(
                    "Share of positive observations · n = valid years · Reference = 50% · Historical frequency only, no forecast."
                )
            elif title.startswith("Cumulative"):
                st.caption(
                    "Each year begins at 100. The series stops at the first missing return."
                )
            elif title.endswith("heatmap"):
                st.caption(
                    "Red indicates losses, green indicates gains and gray indicates missing returns."
                )
            st.plotly_chart(figure, config=config, width="stretch")
    st.subheader("Download CSV")
    for col, (label, data) in zip(
        st.columns(3),
        [
            ("Monthly returns", r),
            ("Seasonality statistics", s),
            ("Cumulative index", index),
        ],
        strict=True,
    ):
        col.download_button(
            label,
            data.to_csv(na_rep="NA"),
            file_name=f"{symbol}_{r.columns[0]}-{r.columns[-1]}_{label.replace(' ', '_')}.csv",
            mime="text/csv",
            width="stretch",
            on_click="ignore",
        )
