# Stock Seasonality Analyzer

This Streamlit dashboard compares monthly returns across the four most recently completed calendar years. Yahoo Finance supplies adjusted daily prices and a separate recent quote. AI analysis is optional.

## Start locally

Install uv, then run these commands in the directory containing app.py.

```powershell
uv python install 3.11
uv sync
uv run streamlit run app.py
```

The repository pins Python 3.11. uv creates .venv and installs the locked application and development dependencies. Open the local URL printed by Streamlit. If the port is busy, run `uv run streamlit run app.py --server.address 127.0.0.1 --server.port 8502`. Stop the server with Ctrl+C. Use Streamlit Settings to select a light or dark theme.

1. Enter a Yahoo symbol such as AAPL or BRK-B and choose **Analyze Stock**. This refreshes the selected snapshot subject to the market cache.
2. Review the table, scrolling horizontally for extremes and counts. The quote may be delayed. A daily bar date means the provider did not return a timestamped quote.
3. In **Seasonality Visualization**, toggle years in the legend, zoom or pan, and use the camera icon to save a chart. The three CSV files use percentage points for returns, an index for cumulative performance and NA for missing cells.
4. Choose **Generate AI Insights** only when you want a model report. A cache miss can incur charges. Expand the usage section to see the response model, tokens and any reported USD cost.

## Configure OpenRouter

For local development, run `Copy-Item .env.example .env` once if you have no .env. Set OPENROUTER_API_KEY in .env to your own key. On a server use deployment environment variables or top-level Streamlit secrets exposed as environment variables. Keep both .env and .streamlit/secrets.toml private. Restart Streamlit after changing settings.

| Setting | Default | Purpose |
| --- | --- | --- |
| OPENROUTER_BASE_URL | https://openrouter.ai/api/v1 | Only accepted endpoint |
| OPENROUTER_MODEL | openai/gpt-4.1-mini | Exact OpenRouter model ID |
| OPENROUTER_TEMPERATURE | 0.2 | Sampling temperature from 0 to 2 |
| OPENROUTER_MAX_TOKENS | 2500 | Completion token budget |
| OPENROUTER_TIMEOUT | 60 | SDK timeout in seconds, with at most two SDK retries |
| APP_NAME, APP_URL | Stock Seasonality Analyzer, empty | Attribution title and optional referring URL |
| MARKET_CACHE_SECONDS | 900 | Shared market snapshot lifetime |
| AI_CACHE_SECONDS | 86400 | Per-session report reuse lifetime |

The SDK checks the model catalog before requesting a completion. The model receives the symbol, company, period, monthly aggregates, indexed paths, warnings and a menu of calculated observations. It selects and ranks evidence for seven sections. Python rejects unknown selections and renders the Markdown, keeping model-written numbers and free-form recommendations out of the display. The year comparison includes every year. Reports are cached by data, prompt version, model and settings. No authenticated client is shared. The app does not try a different model after failure.

## Calculation notes

- January uses the previous December as a baseline. Each month uses the last valid adjusted close supplied in exchange-local time. The app cannot detect an unreported final trading day.
- Monthly return is 100 × (close / prior close − 1). A missing monthly price invalidates that return and the next. A flat return is valid. Win rate is 100 × positive count / valid count.
- The overview weights each valid month equally. Best and worst rank calendar-month means using available years. Ties show the earliest month. Sample standard deviation needs two observations.
- The cumulative chart starts each year at 100 and multiplies by (1 + return / 100) each month. Subtract 100 for the cumulative percentage return. A missing return stops that year’s path. Subsequent years restart independently.
- Research windows are descriptive. Candidates have at least two observations with the same sign as the average. They do not model execution, transaction costs or future performance.

## Development and troubleshooting

```powershell
uv run pytest
uv run ruff check .
uv run ruff format --check .
```

Tests use synthetic prices and mocked external services. No paid key is required. Source modules under utils handle configuration, Yahoo retrieval, calculations, charts and OpenRouter. Components render the two tabs. app.py owns the session and calendar period.

- **No history** — Verify the exchange suffix and listing date. A recent listing may have too few consecutive closes. Retry after a Yahoo rate limit or connectivity issue.
- **Missing metadata** — Price, company and capitalization can be unavailable independently of adjusted history.
- **AI unavailable** — Check the key, credits, model access and provider support for temperature and token limits. Reduce the token budget for credit errors. For truncated JSON, increase the budget or select a model that follows JSON instructions. Wait before retrying a rate limit or timeout. Missing usage or cost is labeled unavailable.
- **Stale results** — Analyze again after cache expiry. A rendered session snapshot stays visible until another analysis. Restart after configuration changes.

This application provides historical stock seasonality analysis for educational and informational purposes only. Past performance does not guarantee future results. A four-year historical sample is statistically limited. AI-generated insights should not be considered financial or investment advice.