"""OpenRouter-only requests with SDK retries and per-session result caching."""

import logging
import os
from time import monotonic

import openai
from openai import OpenAI

from .config import AI_TTL, ENDPOINT, Settings, settings
from .prompts import SYSTEM, VERSION, evidence, payload, render, response_format

log = logging.getLogger(__name__)


class ReportError(ValueError):
    """Safe user-facing failure."""


def client_for(cfg: Settings) -> OpenAI:
    key = os.getenv("OPENROUTER_API_KEY", "").strip()
    if not key or key == "your_openrouter_api_key":
        raise ReportError("OPENROUTER_API_KEY is not configured.")
    headers = {"X-Title": os.getenv("APP_NAME", "Stock Seasonality Analyzer")}
    if url := os.getenv("APP_URL"):
        headers["HTTP-Referer"] = url
    return OpenAI(
        api_key=key,
        base_url=ENDPOINT,
        default_headers=headers,
        timeout=cfg.timeout,
        max_retries=2,
    )


ERRORS = {
    400: "Check model parameters and token limits.",
    401: "Invalid OpenRouter API key.",
    402: "Insufficient OpenRouter credits.",
    403: "Access denied. Check model permissions.",
    404: "Model or provider unavailable.",
    408: "OpenRouter timed out.",
    422: "Unsupported model parameters.",
    429: "Rate limit reached. Retry later.",
    502: "Upstream provider failure.",
    503: "No available provider for this model.",
}


def request(cfg: Settings, data: str, menu: dict) -> dict:
    """Verify model availability and restrict display to validated evidence."""
    with client_for(cfg) as client:
        models = {m.id: m for m in client.models.list().data}
        if cfg.model not in models:
            raise ReportError(
                "Configured model unavailable. Check OPENROUTER_MODEL on OpenRouter."
            )
        supported = getattr(models[cfg.model], "supported_parameters", None) or []
        options = {}
        if "structured_outputs" in supported:
            options["response_format"] = response_format(menu)
        elif "response_format" in supported:
            options["response_format"] = {"type": "json_object"}
        response = client.chat.completions.create(
            model=cfg.model,
            messages=[
                {"role": "system", "content": SYSTEM},
                {"role": "user", "content": data},
            ],
            temperature=cfg.temperature,
            max_tokens=cfg.tokens,
            extra_body={
                "provider": {"require_parameters": True, "allow_fallbacks": False}
            },
            **options,
        )
    try:
        report = render(response.choices[0].message.content, menu)
        usage = getattr(response, "usage", None)
        return dict(
            report=report,
            model=getattr(response, "model", None) or "Unavailable",
            usage={
                k: getattr(usage, k, None)
                for k in ("prompt_tokens", "completion_tokens", "total_tokens", "cost")
            },
        )
    except (ValueError, TypeError, AttributeError, IndexError, KeyError):
        raise ReportError(
            "Empty or malformed report. Retry or check model and token limit."
        ) from None


def insights(d: dict, cache: dict) -> dict:
    cfg = settings()
    data = payload(d)
    key = (VERSION, SYSTEM, cfg, data)
    now = monotonic()
    if key in cache and now - cache[key][0] < AI_TTL:
        return cache[key][1]
    try:
        result = request(cfg, data, evidence(d))
    except openai.APITimeoutError:
        raise ReportError("OpenRouter timed out. Retry later.") from None
    except openai.APIConnectionError:
        raise ReportError(
            "Cannot reach OpenRouter. Check network connectivity."
        ) from None
    except openai.APIStatusError as exc:
        raise ReportError(
            ERRORS.get(exc.status_code, "OpenRouter request failed. Retry later.")
        ) from None
    except ReportError:
        raise
    except Exception as exc:
        log.warning("OpenRouter failure (%s)", type(exc).__name__)
        raise ReportError(
            "OpenRouter returned an unexpected response. Check configuration."
        ) from None
    if len(cache) >= 16:
        cache.pop(next(iter(cache)))
    cache[key] = (now, result)
    return result
