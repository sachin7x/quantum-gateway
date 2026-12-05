"""
vLLM provider adapter for self-hosted models.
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


class VLLMAdapter(OpenAICompatibleAdapter):
    """Adapter for self-hosted vLLM instances."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_name = config.get("model_name", "unknown")
        self.tensor_parallel_size = config.get("tensor_parallel_size", 1)
    
    @property
    def provider_type(self) -> ProviderType:
        return ProviderType.VLLM
    
    @property
    def capabilities(self) -> ModelCapabilities:
        # vLLM supports all OpenAI features
        return ModelCapabilities(
            streaming=True,
            vision=True,  # Depends on model
            tools=True,
            reasoning=True,
            max_context=262144,
            max_output=8192,
        )
    
    def prepare_request(self, request) -> Dict[str, Any]:
        """vLLM uses standard OpenAI format with some extensions."""
        data = super().prepare_request(request)
        # vLLM-specific extensions
        if request.reasoning_effort:
            data["reasoning_effort"] = request.reasoning_effort
        if request.chat_template_kwargs:
            data["chat_template_kwargs"] = request.chat_template_kwargs
        return data
    
    async def list_models(self) -> List[ModelInfo]:
        """List models from vLLM /v1/models endpoint."""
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
                model_id = m.get("id", self.model_name)
                models.append(ModelInfo(
                    id=model_id,
                    display_name=m.get("object", model_id).replace("-", " ").title(),
                    capabilities=self.capabilities,
                    provider=self.provider_type.value,
                    pricing={"input_per_1m": 0, "output_per_1m": 0, "tier": "self-hosted"},
                ))
            return models
        except Exception:
            # Fallback to configured model
            return [ModelInfo(
                id=self.model_name,
                display_name=self.model_name.replace("-", " ").title(),
                capabilities=self.capabilities,
                provider=self.provider_type.value,
                pricing={"input_per_1m": 0, "output_per_1m": 0, "tier": "self-hosted"},
            )]
    
    async def health_check(self) -> ProviderHealth:
        """Check vLLM health via /health endpoint."""
        client = await self._get_client()
        start = time.time()
        try:
            response = await client.get(
                f"{self.base_url}/health",
                headers=self._get_headers(),
                timeout=5.0,
            )
            latency = (time.time() - start) * 1000
            healthy = response.status_code == 200
            return ProviderHealth(
                healthy=healthy,
                latency_ms=latency,
                error_rate=0.0 if healthy else 1.0,
                capacity_available=self.tensor_parallel_size * 4,  # Estimate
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


class GLMVLLMAdapter(VLLMAdapter):
    """GLM-specific vLLM adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_name = config.get("model_name", "glm-4-flash")
    
    @property
    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            streaming=True,
            vision=True,
            tools=True,
            reasoning=True,
            max_context=262144,
            max_output=8192,
        )


class QwenVLLMAdapter(VLLMAdapter):
    """Qwen-specific vLLM adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_name = config.get("model_name", "qwen2.5-72b-instruct")
    
    @property
    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            streaming=True,
            vision=True,
            tools=True,
            reasoning=True,
            max_context=131072,  # Qwen2.5 128K
            max_output=8192,
        )


class LlamaVLLMAdapter(VLLMAdapter):
    """Llama-specific vLLM adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_name = config.get("model_name", "meta-llama/Meta-Llama-3.1-70B-Instruct")
    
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


class NemotronVLLMAdapter(VLLMAdapter):
    """Nemotron-specific vLLM adapter."""
    
    def __init__(self, config: Dict[str, Any]):
        super().__init__(config)
        self.model_name = config.get("model_name", "nvidia/Nemotron-3-Ultra")
    
    @property
    def capabilities(self) -> ModelCapabilities:
        return ModelCapabilities(
            streaming=True,
            vision=False,
            tools=True,
            reasoning=True,
            max_context=131072,
            max_output=8192,
        )
