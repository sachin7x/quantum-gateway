"""
Together.ai provider adapter.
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


class TogetherAdapter(OpenAICompatibleAdapter):
    """Adapter for Together.ai API."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.base_url = config.get("base_url", "https://api.together.xyz/v1")
        self.api_key = config.get("api_key")
        self._model_cache: List[ModelInfo] = []
        self._cache_time = 0
        self._cache_ttl = 3600  # 1 hour
    
    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.TOGETHER
    
    @property
    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            streaming=True,
            vision=True,
            tools=True,
            reasoning=True,
            max_context=131072,
            max_output=8192,
        )
    
    async def list_models(self) -> List[ModelInfo]:
        """List models from Together.ai with caching."""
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
            for m in data:
                model_id = m.get("id", "")
                # Together uses different format
                context = m.get("context_length", 4096)
                
                models.append(ModelInfo(
                    id=model_id,
                    display_name=m.get("name", model_id),
                    capabilities=ModelCapabilities(
                        streaming=True,
                        vision="vision" in str(m.get("type", "")).lower(),
                        tools=True,
                        reasoning=True,
                        max_context=context,
                        max_output=min(context // 4, 8192),
                    ),
                    provider=self.provider_type.value,
                    pricing={
                        "input_per_1m": m.get("pricing", {}).get("input", 0) * 1_000_000,
                        "output_per_1m": m.get("pricing", {}).get("output", 0) * 1_000_000,
                        "tier": "pay-per-token",
                    },
                ))
            
            self._model_cache = models
            self._cache_time = now
            return models
        except Exception:
            return self._model_cache
    
    async def health_check(self) -> ProviderHealth:
        """Check Together.ai health."""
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
                capacity_available=500,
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
