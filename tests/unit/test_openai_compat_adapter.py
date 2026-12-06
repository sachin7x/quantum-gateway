"""Tests for OpenAICompatAdapter request/response handling."""

import json

from packages.providers.base import ChatRequest, ProviderType
from packages.providers.openai_compat_adapter import OpenAICompatAdapter


def _adapter():
    return OpenAICompatAdapter({
        "name": "test-upstream",
        "base_url": "http://upstream.test/v1",
    })


def _req(**kw):
    defaults = {"model": "m/x", "messages": [{"role": "user", "content": "hi"}]}
    defaults.update(kw)
    return ChatRequest(**defaults)


def test_provider_type_is_custom():
    assert _adapter().provider_type == ProviderType.CUSTOM


def test_prepare_request_minimal():
    data = _adapter().prepare_request(_req())
    assert data["model"] == "m/x"
    assert data["stream"] is False
    assert "tools" not in data


def test_prepare_request_optional_fields():
    data = _adapter().prepare_request(_req(
        stream=True, tools=[{"type": "function"}], tool_choice="auto",
        temperature=0.1, max_tokens=64, seed=42,
    ))
    assert data["stream"] is True
    assert data["tools"]
    assert data["tool_choice"] == "auto"
    assert data["max_tokens"] == 64
    assert data["seed"] == 42


def test_parse_response_standard_openai():
    adapter = _adapter()
    raw = {
        "id": "chatcmpl-1",
        "choices": [{"message": {"role": "assistant", "content": "hello"},
                     "finish_reason": "stop"}],
        "usage": {"prompt_tokens": 3, "completion_tokens": 2, "total_tokens": 5},
    }
    resp = adapter.parse_response(raw, "m/x")
    assert resp.id == "chatcmpl-1"
    assert resp.model == "m/x"
    assert resp.choices[0]["message"]["content"] == "hello"
    assert resp.usage["total_tokens"] == 5
    assert resp.provider == "custom"


def test_parse_stream_chunk():
    adapter = _adapter()
    chunk = {
        "id": "chatcmpl-2",
        "choices": [{"index": 0, "delta": {"content": "he"}, "finish_reason": None}],
    }
    parsed = adapter.parse_stream_chunk(json.dumps(chunk).encode(), "m/x")
    assert parsed is not None
    assert parsed.id == "chatcmpl-2"
    assert parsed.choices[0]["delta"]["content"] == "he"


def test_parse_stream_chunk_ignores_non_choice_payloads():
    adapter = _adapter()
    assert adapter.parse_stream_chunk(b'{"usage": {}}', "m/x") is None
    assert adapter.parse_stream_chunk(b"not json", "m/x") is None
