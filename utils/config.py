"""Server-side configuration. Credentials are read only on demand."""

import math
import os
from dataclasses import dataclass

from dotenv import load_dotenv

load_dotenv()
ENDPOINT = "https://openrouter.ai/api/v1"
MODEL = os.getenv("OPENROUTER_MODEL", "openai/gpt-4.1-mini").strip()


def ttl(name: str, default: int) -> int:
    value = os.getenv(name, "")
    return (
        int(value)
        if value.isdecimal() and len(value) <= 9 and int(value) > 0
        else default
    )


MARKET_TTL = ttl("MARKET_CACHE_SECONDS", 900)
AI_TTL = ttl("AI_CACHE_SECONDS", 86400)


@dataclass(frozen=True)
class Settings:
    model: str
    temperature: float
    tokens: int
    timeout: float


def settings() -> Settings:
    """Reject untrusted destinations before constructing an SDK client."""
    if os.getenv("OPENROUTER_BASE_URL", ENDPOINT).rstrip("/") != ENDPOINT:
        raise ValueError("OPENROUTER_BASE_URL must be https://openrouter.ai/api/v1.")
    if not MODEL or "/" not in MODEL or any(c.isspace() for c in MODEL):
        raise ValueError("Set OPENROUTER_MODEL to a provider/model identifier.")
    try:
        cfg = Settings(
            MODEL,
            float(os.getenv("OPENROUTER_TEMPERATURE", "0.2")),
            int(os.getenv("OPENROUTER_MAX_TOKENS", "2500")),
            float(os.getenv("OPENROUTER_TIMEOUT", "60")),
        )
        if not (
            0 <= cfg.temperature <= 2
            and cfg.tokens > 0
            and math.isfinite(cfg.timeout)
            and cfg.timeout > 0
        ):
            raise ValueError
        return cfg
    except ValueError:
        raise ValueError(
            "Check OpenRouter temperature (0–2), token limit and timeout (both positive)."
        ) from None
