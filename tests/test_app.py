from datetime import date
from pathlib import Path
from unittest.mock import patch

from streamlit.testing.v1 import AppTest


def test_dashboard(data, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY", raising=False)
    end = date.today().year - 1
    for k in ("returns", "index"):
        data[k].columns = range(end - 3, end + 1)
    with patch("components.stock_analysis_tab.fetch", return_value=data) as fetch:
        app = AppTest.from_file(
            str(Path(__file__).resolve().parents[1] / "app.py")
        ).run(timeout=30)
        assert len(app.tabs) == 2 and not app.metric
        app.text_input[0].set_value(" aapl ")
        app.button[0].click().run()
        assert not app.exception and not app.error
        assert len(app.metric) == 8 and len(app.get("plotly_chart")) == 5
        assert len(app.get("download_button")) == 3
        app.button[1].click().run()
        assert app.error and not app.exception and len(app.get("plotly_chart")) == 5
        app.checkbox[0].uncheck().run()
        fetch.assert_called_once_with("AAPL", end)
        app.text_input[0].set_value("!")
        app.button[0].click().run()
        assert app.error and not app.metric
