from datetime import date
from unittest.mock import patch

import pandas as pd
import pytest

from utils.data_processing import analyze, bounds, fetch, month_ends, ticker


@pytest.mark.parametrize("raw", ["", "   ", "a/b", "$AAPL", "X Y", "BAD;", "x" * 21])
def test_invalid(raw):
    with pytest.raises(ValueError):
        ticker(raw)


def test_period():
    assert ticker(" brk-b ") == "BRK-B"
    assert bounds(2025) == (date(2021, 12, 1), date(2026, 1, 1))


def test_local_closes():
    df = pd.DataFrame(
        {"Adj Close": [3, 2, 0, None, 5]},
        index=pd.to_datetime(
            [
                "2022-01-31 22:00",
                "2022-01-25 22:00",
                "2022-02-28 22:00",
                "2022-03-31 22:00",
                "2022-04-30 22:00",
            ]
        ).tz_localize("America/New_York"),
    )
    assert month_ends(df).to_dict() == {
        pd.Period("2022-01"): 3,
        pd.Period("2022-04"): 5,
    }


def test_missing(history):
    d = analyze(history.drop(history.index[1]), 2025)
    assert d["summary"]["count"] == 46 and d["warnings"]
    assert d["returns"][2022].iloc[:2].isna().all()
    with pytest.raises(ValueError):
        analyze(history.iloc[:1], 2025)
    with pytest.raises(ValueError):
        analyze(pd.DataFrame(), 2025)


def test_cached_fetch(history):
    fetch.clear()
    with patch("utils.data_processing.yf.Ticker") as factory:
        stock = factory.return_value
        stock.history.return_value = history
        stock.info = {"regularMarketPrice": 41, "regularMarketTime": 1700000000}
        assert fetch("ABC", 2025)["price"] == 41
        fetch("ABC", 2025)
        assert stock.history.call_count == 1
        assert stock.history.call_args.kwargs["auto_adjust"] is False
        stock.history.side_effect = RuntimeError
        with pytest.raises(ValueError, match="Yahoo"):
            fetch("XYZ", 2025)
    fetch.clear()
