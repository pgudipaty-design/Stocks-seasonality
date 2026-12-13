"""Returns in percentage points, indexed by calendar month and year."""

import calendar

import numpy as np
import pandas as pd

MONTHS = list(calendar.month_name)[1:]


def monthly_returns(closes: pd.Series, end_year: int) -> pd.DataFrame:
    """Include the preceding December and preserve both sides of gaps."""
    periods = pd.period_range(f"{end_year - 4}-12", f"{end_year}-12", freq="M")
    prices = closes.reindex(periods)
    prices = prices.where(np.isfinite(prices) & (prices > 0))
    changes = prices.pct_change(fill_method=None).iloc[1:] * 100
    return pd.DataFrame(
        changes.to_numpy().reshape(4, 12).T,
        index=pd.Index(MONTHS, name="Month"),
        columns=range(end_year - 3, end_year + 1),
    ).replace([np.inf, -np.inf], np.nan)


def statistics(r: pd.DataFrame) -> pd.DataFrame:
    """Sample volatility needs at least two observations. Flat months count."""
    n = r.count(axis=1)
    up = r.gt(0).sum(axis=1)
    return pd.DataFrame(
        {
            "Average": r.mean(axis=1),
            "Median": r.median(axis=1),
            "High": r.max(axis=1),
            "Low": r.min(axis=1),
            "Volatility": r.std(axis=1, ddof=1),
            "Positive": up,
            "Negative": r.lt(0).sum(axis=1),
            "Flat": r.eq(0).sum(axis=1),
            "Win rate": 100 * up / n.where(n > 0),
            "Valid": n,
        }
    )


def cumulative(r: pd.DataFrame) -> pd.DataFrame:
    """Yearly index. An unknown return invalidates the remaining path."""
    base = pd.DataFrame(
        100.0, index=pd.Index(["Start"], name="Month"), columns=r.columns
    )
    return pd.concat([base, (1 + r / 100).cumprod(skipna=False) * 100])


def overview(r: pd.DataFrame) -> dict:
    values = r.to_numpy()
    valid = values[np.isfinite(values)]
    if not valid.size:
        raise ValueError(
            "Insufficient history. Try a symbol with consecutive monthly closes."
        )
    means = r.mean(axis=1)
    return dict(
        average=float(valid.mean()),
        win=float((valid > 0).mean() * 100),
        best=means.idxmax(),
        worst=means.idxmin(),
        count=int(valid.size),
    )
