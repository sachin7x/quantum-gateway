"""Tests for packages.providers.router — routing strategies, fallback, model sync."""

import pytest

from packages.providers.base import (
    BaseProviderAdapter,
    ChatRequest,
    ChatResponse,
    ModelCapabilities,
    ModelInfo,
    ProviderHealth,
    ProviderType,
    StreamChunk,
)
from packages.providers.router import ModelRouter, RoutingStrategy


class FakeAdapter(BaseProviderAdapter):
    """Minimal in-memory provider adapter for router tests."""

    def __init__(self, config=None, models=None, fail=False):
        super().__init__(config or {})
        self._models = models or []
        self.fail = fail
        self.calls = 0

    @property
    def provider_type(self):
        return ProviderType.CUSTOM

    @property
    def capabilities(self):
        return ModelCapabilities(streaming=True, tools=True, max_context=8192)

    def prepare_request(self, request):
        return {"model": request.model, "messages": request.messages}

    def parse_response(self, response, model):
        return ChatResponse(id="x", model=model, choices=[], usage={}, provider="fake")

    def parse_stream_chunk(self, chunk, model):
        return None

    async def list_models(self):
        return [
            ModelInfo(id=m, display_name=m, capabilities=self.capabilities, provider="fake")
            for m in self._models
        ]

    async def health_check(self):
        return ProviderHealth(
            healthy=not self.fail, latency_ms=1.0, error_rate=0.0,
            capacity_available=10, last_check=0.0,
        )

    async def chat_completions(self, request):
        self.calls += 1
        if self.fail:
            raise RuntimeError("provider down")
        return ChatResponse(
            id="chatcmpl-fake", model=request.model,
            choices=[{"message": {"role": "assistant", "content": "ok"},
                      "finish_reason": "stop"}],
            usage={"prompt_tokens": 1, "completion_tokens": 1, "total_tokens": 2},
            provider="fake",
        )


def _req(model="m1"):
    return ChatRequest(model=model, messages=[{"role": "user", "content": "hi"}])


def test_register_and_route_single_provider():
    r = ModelRouter()
    r.register_provider("p1", FakeAdapter(), ["m1"], priority=10)
    d = r.route("m1")
    assert d.provider_id == "p1"
    assert d.model_id == "m1"
    assert d.fallback_providers == []


def test_route_unknown_model_raises():
    r = ModelRouter()
    r.register_provider("p1", FakeAdapter(), ["m1"])
    with pytest.raises(ValueError, match="No available providers"):
        r.route("nonexistent")


def test_priority_strategy_selects_lowest_priority_number():
    r = ModelRouter()
    r.register_provider("cheap", FakeAdapter(), ["m1"], priority=10)
    r.register_provider(" pricey", FakeAdapter(), ["m1"], priority=90)
    d = r.route("m1", strategy=RoutingStrategy.PRIORITY)
    assert d.provider_id == "cheap"
    assert [pid for pid, _ in d.fallback_providers] == [" pricey"]


def test_cost_optimized_prefers_self_hosted():
    from packages.providers.openrouter_adapter import OpenRouterAdapter
    from packages.providers.vllm_adapter import VLLMAdapter

    r = ModelRouter()
    v = VLLMAdapter({"base_url": "http://x", "model_name": "m"})
    ext = OpenRouterAdapter({"base_url": "http://y", "api_key": "k"})
    r.register_provider("vllm", v, ["m1"], priority=100)
    r.register_provider("ext", ext, ["m1"], priority=10)
    d = r.route("m1", strategy=RoutingStrategy.COST_OPTIMIZED)
    assert d.provider_id == "vllm"  # self-hosted wins despite worse priority


def test_disabled_provider_not_routed():
    r = ModelRouter()
    r.register_provider("off", FakeAdapter(), ["m1"], enabled=False)
    with pytest.raises(ValueError):
        r.route("m1")


def test_sync_provider_models_populates_dynamic_models():
    import asyncio

    r = ModelRouter()
    r.register_provider("dyn", FakeAdapter(models=["a", "b"]), [])
    n = asyncio.run(r.sync_provider_models("dyn"))
    assert n == 2
    d = r.route("a")
    assert d.provider_id == "dyn"


def test_sync_all_models_skips_static_and_disabled():
    r = ModelRouter()
    r.register_provider("static", FakeAdapter(models=["s1"]), ["s1"])
    r.register_provider("dyn", FakeAdapter(models=["d1"]), [])
    r.register_provider("off", FakeAdapter(models=["o1"]), [], enabled=False)
    import asyncio
    results = asyncio.run(r.sync_all_models())
    assert results == {"dyn": 1}
    assert r.route("d1").provider_id == "dyn"


def test_execute_with_fallback_uses_secondary_on_failure():
    r = ModelRouter()
    bad = FakeAdapter(fail=True)
    good = FakeAdapter()
    r.register_provider("bad", bad, ["m1"], priority=10)
    r.register_provider("good", good, ["m1"], priority=90)
    d = r.route("m1", strategy=RoutingStrategy.PRIORITY)
    assert d.provider_id == "bad"

    import asyncio
    resp = asyncio.run(r.execute_with_fallback(_req(), d))
    assert resp.id == "chatcmpl-fake"
    assert good.calls == 1


def test_execute_with_fallback_all_fail_raises():
    r = ModelRouter()
    r.register_provider("bad1", FakeAdapter(fail=True), ["m1"], priority=10)
    r.register_provider("bad2", FakeAdapter(fail=True), ["m1"], priority=20)
    d = r.route("m1")
    import asyncio
    with pytest.raises(RuntimeError, match="provider down"):
        asyncio.run(r.execute_with_fallback(_req(), d))
