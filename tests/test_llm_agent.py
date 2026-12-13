import json
from types import SimpleNamespace as NS
from unittest.mock import patch

import openai
import pytest

from utils import config
from utils import llm_agent as agent
from utils.prompts import evidence, payload


@pytest.fixture
def sdk(monkeypatch, data):
    monkeypatch.setenv("OPENROUTER_API_KEY", "test-only")
    monkeypatch.setenv("OPENROUTER_BASE_URL", config.ENDPOINT)
    monkeypatch.setattr(config, "MODEL", "openai/test")
    with patch.object(agent, "OpenAI") as factory:
        api = factory.return_value.__enter__.return_value
        api.models.list.return_value.data = [NS(id="openai/test")]
        content = json.dumps({k: list(v)[:2] for k, v in evidence(data).items()})
        api.chat.completions.create.return_value = NS(
            model="reported",
            usage=NS(total_tokens=190, cost=0.01),
            choices=[NS(message=NS(content=content))],
        )
        yield factory, api


def test_request(sdk, data, monkeypatch):
    factory, api = sdk
    cache = {}
    out = agent.insights(data, cache)
    assert out["report"].count("####") == 7
    assert out["usage"]["cost"] == 0.01 and out["model"] == "reported"
    assert factory.call_args.kwargs["base_url"] == "https://openrouter.ai/api/v1"
    assert factory.call_args.kwargs["max_retries"] == 2
    agent.insights(data, cache)
    assert api.chat.completions.create.call_count == 1
    monkeypatch.setenv("OPENROUTER_TEMPERATURE", "0.4")
    agent.insights(data, cache)
    assert api.chat.completions.create.call_count == 2
    data["symbol"] = "XYZ"
    agent.insights(data, cache)
    assert api.chat.completions.create.call_count == 3


def test_nulls(data):
    data["returns"].iloc[0, 0] = float("inf")
    assert json.loads(payload(data))["returns"]["data"][0][0] is None


def test_disabled(sdk, data, monkeypatch):
    monkeypatch.delenv("OPENROUTER_API_KEY")
    with pytest.raises(ValueError, match="not configured"):
        agent.insights(data, {})
    monkeypatch.setenv("OPENROUTER_BASE_URL", "https://example.com")
    with pytest.raises(ValueError, match="BASE_URL"):
        agent.insights(data, {})
    sdk[0].assert_not_called()


def test_unavailable(sdk, data):
    sdk[1].models.list.return_value.data = []
    with pytest.raises(ValueError, match="unavailable"):
        agent.insights(data, {})
    sdk[1].chat.completions.create.assert_not_called()


@pytest.mark.parametrize("content", [None, "", "{}", "Buy 100% now", "[]"])
def test_malformed(sdk, data, content):
    sdk[1].chat.completions.create.return_value.choices[0].message.content = content
    with pytest.raises(ValueError, match="malformed"):
        agent.insights(data, {})


@pytest.mark.parametrize("code", list(agent.ERRORS))
def test_failures(sdk, data, code):
    sdk[1].chat.completions.create.side_effect = openai.APIStatusError(
        "sensitive",
        response=NS(
            status_code=code,
            request=NS(headers={}),
            headers={},
            history=[],
            next_request=None,
        ),
        body=None,
    )
    with pytest.raises(ValueError) as err:
        agent.insights(data, {})
    assert str(err.value) == agent.ERRORS[code]


@pytest.mark.parametrize("error", [openai.APITimeoutError, openai.APIConnectionError])
def test_network(sdk, data, error):
    sdk[1].models.list.side_effect = error(request=NS(headers={}))
    with pytest.raises(ValueError, match="OpenRouter"):
        agent.insights(data, {})


def test_unreported_usage(sdk, data):
    sdk[1].chat.completions.create.return_value.usage = None
    result = agent.insights(data, {})
    assert all(v is None for v in result["usage"].values())


def test_unexpected_error_redacted(sdk, data):
    sdk[1].models.list.side_effect = ValueError("secret")
    with pytest.raises(ValueError, match="unexpected") as err:
        agent.insights(data, {})
    assert "secret" not in str(err.value)


def test_unknown_evidence(sdk, data):
    message = sdk[1].chat.completions.create.return_value.choices[0].message
    choices = json.loads(message.content)
    choices["Executive Summary"] = ["Guaranteed 100%"]
    message.content = json.dumps(choices)
    with pytest.raises(ValueError, match="malformed"):
        agent.insights(data, {})
