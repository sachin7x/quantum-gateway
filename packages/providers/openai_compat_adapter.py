"""
Generic OpenAI-compatible provider adapter.

Works with any upstream that exposes the OpenAI /v1 API surface:
ollama-proxy, LM Studio, vLLM, TGI, LocalAI, Llamafile, etc.
Models are discovered dynamically from GET {base_url}/models.
"""

from typing import Dict, Any, List
import time

from .base import (
    ModelCapabilities,
    ModelInfo,
    ProviderHealth,
    ProviderType,
    OpenAICompatibleAdapter,
)


class OpenAICompatAdapter(OpenAICompatibleAdapter):
    """Adapter for generic OpenAI-compatible inference endpoints."""

    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.provider_name = config.get("name", "openai-compat")
        self._model_cache: List[ModelInfo] = []
        self._cache_time = 0.0
        self._cache_ttl = float(config.get("model_cache_ttl", 300))

    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.CUSTOM

    @property
    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            streaming=True,
            vision=False,
            tools=True,
            reasoning=False,
            max_context=131072,
            max_output=8192,
        )

    async def list_models(self) -> List[ModelInfo]:
        """List models from the upstream /models endpoint with caching."""
        now = time.time()
        if self._model_cache and (now - self._cache_time) < self._cache_ttl:
            return self._model_cache

        client = await self._get_client()
        try:
            response = await client.get(
                f"{self.base_url}/models",
                headers=self._get_headers(),
            )
            response.raise_for_status()
            data = response.json()

            models = []
            for m in data.get("data", []):
                model_id = m.get("id", "")
                if not model_id:
                    continue
                models.append(ModelInfo(
                    id=model_id,
                    display_name=m.get("id", model_id),
                    capabilities=self.capabilities,
                    provider=self.provider_name,
                    pricing={"input_per_1m": 0, "output_per_1m": 0, "tier": "self-hosted"},
                ))

            if models:
                self._model_cache = models
                self._cache_time = now
            return models or self._model_cache
        except Exception:
            return self._model_cache

    async def health_check(self) -> ProviderHealth:
        """Check upstream health via /models."""
        client = await self._get_client()
        start = time.time()
        try:
            response = await client.get(
                f"{self.base_url}/models",
                headers=self._get_headers(),
                timeout=10.0,
            )
            latency = (time.time() - start) * 1000
            healthy = response.status_code == 200
            return ProviderHealth(
                healthy=healthy,
                latency_ms=latency,
                error_rate=0.0 if healthy else 1.0,
                capacity_available=100 if healthy else 0,
                last_check=time.time(),
            )
        except Exception:
            return ProviderHealth(
                healthy=False,
                latency_ms=(time.time() - start) * 1000,
                error_rate=1.0,
                capacity_available=0,
                last_check=time.time(),
            )
