"""
OpenRouter provider adapter.
"""

from typing import Dict, Any, List
from .base import (
    BaseProviderAdapter, 
    ProviderType, 
    ModelCapabilities, 
    ModelInfo, 
    ProviderHealth,
    OpenAICompatibleAdapter,
)
import httpx
import time


class OpenRouterAdapter(OpenAICompatibleAdapter):
    """Adapter for OpenRouter API."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get("base_url", "https://openrouter.ai/api/v1")
        self.api_key = config.get("api_key")
        self.site_url = config.get("site_url", "https://quantum-gateway.io")
        self.app_name = config.get("app_name", "Quantum Gateway")
        self._model_cache: List[ModelInfo] = []
        self._cache_time = 0
        self._cache_ttl = 3600  # 1 hour
    
    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.OPENROUTER
    
    @property
    def capabilities(self) -> ModelCapabilities:
        # OpenRouter supports everything (depends on upstream model)
        return ModelCapabilities(
            streaming=True,
            vision=True,
            tools=True,
            reasoning=True,
            max_context=262144,
            max_output=8192,
        )
    
    def _get_headers(self) -> Dict[str, str]:
        headers = super()._get_headers()
        headers["HTTP-Referer"] = self.site_url
        headers["X-Title"] = self.app_name
        return headers
    
    async def list_models(self) -> List[ModelInfo]:
        """List models from OpenRouter with caching."""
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
                # Parse context length from model ID or use default
                context = m.get("context_length", 4096)
                
                models.append(ModelInfo(
                    id=model_id,
                    display_name=m.get("name", model_id),
                    capabilities=ModelCapabilities(
                        streaming=True,
                        vision="vision" in m.get("architecture", {}).get("modality", ""),
                        tools=True,
                        reasoning=True,
                        max_context=context,
                        max_output=min(context // 4, 8192),
                    ),
                    provider=self.provider_type.value,
                    pricing={
                        "input_per_1m": m.get("pricing", {}).get("prompt", 0) * 1_000_000,
                        "output_per_1m": m.get("pricing", {}).get("completion", 0) * 1_000_000,
                        "tier": "pay-per-token",
                    },
                ))
            
            self._model_cache = models
            self._cache_time = now
            return models
        except Exception:
            return self._model_cache  # Return stale cache on error
    
    async def health_check(self) -> ProviderHealth:
        """Check OpenRouter health."""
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
                capacity_available=1000,  # High capacity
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
