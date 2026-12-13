import pandas as pd
import pytest

from utils.data_processing import analyze


@pytest.fixture
def history():
    return pd.DataFrame(
        {"Adj Close": [100, 110, 99, 99] + list(range(100, 145))},
        index=pd.date_range("2021-12-31", periods=49, freq="ME", tz="America/New_York"),
    )


@pytest.fixture
def data(history):
    return analyze(history, 2025) | dict(
        symbol="AAPL",
        name="Apple",
        asof="today",
        currency="USD",
        cap=1234567,
        price=123.4,
    )
