import numpy as np
import pandas as pd
import pytest

from utils.portfolio_math import cumulative, overview, statistics


def test_january_and_compounding(data):
    r = data["returns"]
    assert list(r.columns) == [2022, 2023, 2024, 2025]
    assert r.iloc[:3, 0].tolist() == pytest.approx([10, -10, 0])
    assert data["index"][2022].iloc[:4].tolist() == pytest.approx([100, 110, 99, 99])
    assert data["index"].loc["December", 2025] == pytest.approx(144 / 132 * 100)


def test_gaps():
    r = pd.DataFrame({2022: [10, np.nan, 5], 2023: [0, -10, 10]})
    assert cumulative(r)[2022].iloc[2:].isna().all()
    assert cumulative(r)[2023].iloc[-1] == pytest.approx(99)
    assert overview(r)["win"] == 60


def test_statistics():
    s = statistics(
        pd.DataFrame([[10, -10, 0, np.nan], [None] * 4, [4, None, None, None]])
    )
    assert s.iloc[0].tolist() == pytest.approx([0, 0, 10, -10, 10, 1, 1, 1, 100 / 3, 3])
    assert pd.isna(s.loc[1, "Win rate"]) and s.loc[1, "Valid"] == 0
    assert np.isnan(s.loc[2, "Volatility"])
    assert s.loc[2, "Win rate"] == 100
