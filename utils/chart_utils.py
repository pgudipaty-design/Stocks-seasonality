"""Interactive charts using one stable palette across calendar years."""

import numpy as np
import pandas as pd
import plotly.graph_objects as go

COLORS = ["#3782eb", "#f59e0b", "#a875ed", "#0aa696"]
GREEN, RED = "#10976f", "#e35360"


def layout(fig: go.Figure, ylabel: str, height: int = 360) -> go.Figure:
    fig.update_layout(
        height=height,
        margin=dict(t=40, b=12, l=5, r=5),
        legend=dict(orientation="h", y=1.04, yanchor="bottom"),
        yaxis_title=ylabel,
        xaxis_title="Calendar month",
        hovermode="closest",
    )
    fig.update_yaxes(zeroline=True, zerolinewidth=1.5, zerolinecolor="#8996a7")
    return fig


def lines(
    data: pd.DataFrame, symbol: str, average: bool = False, indexed: bool = False
) -> go.Figure:
    fig = go.Figure()
    x = [m[:3] if m != "Start" else m for m in data.index]
    for year, color in zip(data, COLORS, strict=True):
        fig.add_scatter(
            x=x,
            y=data[year].tolist(),
            name=str(year),
            mode="lines+markers",
            connectgaps=False,
            line=dict(color=color, width=2.5),
            marker_size=7,
            hovertemplate=symbol
            + " · "
            + str(year)
            + " · %{x}<br>%{y:.2f}"
            + ("" if indexed else "%")
            + "<extra></extra>",
        )
    if average:
        fig.add_scatter(
            x=x,
            y=data.mean(axis=1).tolist(),
            name="Average",
            mode="lines",
            line=dict(color="#8895a8", width=4, dash="dash"),
            hovertemplate=symbol + " · Average · %{x}<br>%{y:.2f}%<extra></extra>",
        )
    if not indexed:
        fig.update_yaxes(ticksuffix="%")
        fig.add_hline(y=0, line_color="#8692a4")
    return layout(fig, "Index · start = 100" if indexed else "Monthly return", 425)


def bars(stats: pd.DataFrame, win: bool = False) -> go.Figure:
    y = stats["Win rate" if win else "Average"]
    labels = [
        ("—" if pd.isna(v) else f"{v:.1f}%") + (f"<br>n={n}" if win else "")
        for v, n in zip(y, stats.Valid, strict=True)
    ]
    fig = go.Figure(
        go.Bar(
            x=[m[:3] for m in y.index],
            y=y.tolist(),
            text=labels,
            textposition="outside",
            cliponaxis=False,
            marker_color="#4085db"
            if win
            else [GREEN if v > 0 else RED if v < 0 else "#909aaa" for v in y],
            customdata=stats.Valid.tolist(),
            hovertemplate="%{x} · %{y:.2f}% · n=%{customdata}<extra></extra>",
        )
    )
    fig.add_hline(
        y=50 if win else 0, line_dash="dot" if win else "solid", line_color="#8996a7"
    )
    fig.update_yaxes(ticksuffix="%")
    if win:
        fig.update_yaxes(range=[0, 120], dtick=25)
    for i, v in enumerate(y):
        if pd.isna(v):
            fig.add_annotation(
                x=i, y=0, text=labels[i], showarrow=False, yanchor="bottom"
            )
    return layout(fig, "Historical win rate" if win else "Average return")


def heatmap(r: pd.DataFrame) -> go.Figure:
    limit = max(float(np.nanmax(np.abs(r.to_numpy()))), 0.01)
    z = r.T.to_numpy()
    fig = go.Figure(
        go.Heatmap(
            x=[m[:3] for m in r.index],
            y=r.columns.astype(str).tolist(),
            z=z.tolist(),
            zmin=-limit,
            zmax=limit,
            colorscale=[[0, "#ee7680"], [0.5, "#edf1f5"], [1, "#37c798"]],
            text=[["—" if np.isnan(v) else f"{v:.1f}%" for v in row] for row in z],
            texttemplate="%{text}",
            textfont_color="#142637",
            xgap=3,
            ygap=3,
            showscale=False,
            hoverongaps=False,
            hovertemplate="%{x} %{y} · %{z:.2f}%<extra></extra>",
        )
    )
    fig.update_yaxes(type="category", autorange="reversed")
    fig.update_layout(plot_bgcolor="#99a5b6")
    return layout(fig, "Year", 300)
