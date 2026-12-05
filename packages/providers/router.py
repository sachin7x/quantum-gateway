"""
Model router for Quantum Gateway.
Routes requests to optimal provider based on strategy.
"""

from typing import Dict, Any, List, Optional, Tuple, AsyncGenerator
from enum import Enum
from dataclasses import dataclass, field
import asyncio
import time
import random
from collections import defaultdict

from .base import BaseProviderAdapter, ProviderType, ModelInfo, ProviderHealth, ChatRequest, StreamChunk, ChatResponse
from .vllm_adapter import VLLMAdapter, GLMVLLMAdapter, QwenVLLMAdapter, LlamaVLLMAdapter, NemotronVLLMAdapter
from .openrouter_adapter import OpenRouterAdapter
from .together_adapter import TogetherAdapter
from .openai_compat_adapter import OpenAICompatAdapter


class RoutingStrategy(Enum):
    COST_OPTIMIZED = "cost_optimized"
    LATENCY_OPTIMIZED = "latency_optimized"
    CAPABILITY_MATCH = "capability_match"
    AVAILABILITY = "availability"
    ROUND_ROBIN = "round_robin"
    PRIORITY = "priority"


@dataclass
class ProviderEntry:
    """Provider registry entry."""
    adapter: BaseProviderAdapter
    provider_id: str = ""
    priority: int = 100
    models: List[str] = field(default_factory=list)
    enabled: bool = True
    health: Optional[ProviderHealth] = None
    last_health_check: float = 0
    circuit_breaker_open: bool = False
    circuit_breaker_failures: int = 0
    circuit_breaker_last_failure: float = 0


@dataclass
class RoutingDecision:
    """Result of routing decision."""
    provider: BaseProviderAdapter
    provider_id: str
    model_id: str
    strategy: RoutingStrategy
    fallback_providers: List[Tuple[str, BaseProviderAdapter]] = field(default_factory=list)


class ModelRouter:
    """
    Intelligent model router with multiple strategies and fallback chains.
    """
    
    def __init__(self, default_strategy: RoutingStrategy = RoutingStrategy.CAPABILITY_MATCH):
        self.providers: Dict[str, ProviderEntry] = {}
        self.model_to_providers: Dict[str, List[str]] = defaultdict(list)
        self.default_strategy = default_strategy
        self.round_robin_counters: Dict[str, int] = defaultdict(int)
        self.health_check_interval = 30.0  # seconds
        self.circuit_breaker_threshold = 5
        self.circuit_breaker_timeout = 60.0  # seconds
        self._health_check_task: Optional[asyncio.Task] = None
    
    def register_provider(
        self,
        provider_id: str,
        adapter: BaseProviderAdapter,
        models: List[str],
        priority: int = 100,
        enabled: bool = True,
    ):
        """Register a provider with its supported models."""
        entry = ProviderEntry(
            adapter=adapter,
            provider_id=provider_id,
            priority=priority,
            models=models,
            enabled=enabled,
        )
        self.providers[provider_id] = entry
        
        for model in models:
            self.model_to_providers[model].append(provider_id)
            # Sort by priority
            self.model_to_providers[model].sort(
                key=lambda p: self.providers[p].priority
            )
    
    def unregister_provider(self, provider_id: str):
        """Unregister a provider."""
        if provider_id in self.providers:
            entry = self.providers[provider_id]
            for model in entry.models:
                if provider_id in self.model_to_providers[model]:
                    self.model_to_providers[model].remove(provider_id)
            del self.providers[provider_id]
    
    async def start_health_checks(self):
        """Start background health checks."""
        if self._health_check_task is None or self._health_check_task.done():
            self._health_check_task = asyncio.create_task(self._health_check_loop())
    
    async def stop_health_checks(self):
        """Stop background health checks."""
        if self._health_check_task and not self._health_check_task.done():
            self._health_check_task.cancel()
            try:
                await self._health_check_task
            except asyncio.CancelledError:
                pass
    
    async def _health_check_loop(self):
        """Periodic health check for all providers."""
        while True:
            try:
                await self._check_all_providers()
            except Exception:
                pass  # Log error
            await asyncio.sleep(self.health_check_interval)
    
    async def _check_all_providers(self):
        """Check health of all registered providers."""
        tasks = []
        for provider_id, entry in self.providers.items():
            if entry.enabled:
                tasks.append(self._check_provider(provider_id, entry))
        
        if tasks:
            await asyncio.gather(*tasks, return_exceptions=True)
    
    async def _check_provider(self, provider_id: str, entry: ProviderEntry):
        """Check health of a single provider."""
        try:
            health = await entry.adapter.health_check()
            entry.health = health
            entry.last_health_check = time.time()
            
            # Handle circuit breaker
            if health.healthy:
                entry.circuit_breaker_failures = 0
                if entry.circuit_breaker_open:
                    # Check if timeout has passed
                    if time.time() - entry.circuit_breaker_last_failure > self.circuit_breaker_timeout:
                        entry.circuit_breaker_open = False
            else:
                entry.circuit_breaker_failures += 1
                entry.circuit_breaker_last_failure = time.time()
                if entry.circuit_breaker_failures >= self.circuit_breaker_threshold:
                    entry.circuit_breaker_open = True
        except Exception:
            entry.circuit_breaker_failures += 1
            entry.circuit_breaker_last_failure = time.time()
            if entry.circuit_breaker_failures >= self.circuit_breaker_threshold:
                entry.circuit_breaker_open = True
    
    def get_available_providers(self, model: str) -> List[ProviderEntry]:
        """Get healthy, enabled providers for a model."""
        provider_ids = self.model_to_providers.get(model, [])
        available = []
        for pid in provider_ids:
            entry = self.providers.get(pid)
            if entry and entry.enabled and not entry.circuit_breaker_open:
                available.append(entry)
        return available
    
    def route(
        self,
        model: str,
        strategy: Optional[RoutingStrategy] = None,
        required_capabilities: Optional[Dict[str, bool]] = None,
    ) -> RoutingDecision:
        """Route request to best provider."""
        strategy = strategy or self.default_strategy
        available = self.get_available_providers(model)
        
        if not available:
            raise ValueError(f"No available providers for model: {model}")
        
        # Filter by capabilities if required
        if required_capabilities:
            filtered = []
            for entry in available:
                caps = entry.adapter.capabilities
                match = True
                for cap, required in required_capabilities.items():
                    if required and not getattr(caps, cap, False):
                        match = False
                        break
                if match:
                    filtered.append(entry)
            if filtered:
                available = filtered
        
        # Apply routing strategy
        if strategy == RoutingStrategy.COST_OPTIMIZED:
            selected = self._route_cost_optimized(available)
        elif strategy == RoutingStrategy.LATENCY_OPTIMIZED:
            selected = self._route_latency_optimized(available)
        elif strategy == RoutingStrategy.CAPABILITY_MATCH:
            selected = self._route_capability_match(available, required_capabilities or {})
        elif strategy == RoutingStrategy.AVAILABILITY:
            selected = self._route_availability(available)
        elif strategy == RoutingStrategy.ROUND_ROBIN:
            selected = self._route_round_robin(model, available)
        elif strategy == RoutingStrategy.PRIORITY:
            selected = self._route_priority(available)
        else:
            selected = available[0]
        
        # Build fallback chain (all other available providers, priority order)
        fallback = sorted((e for e in available if e is not selected), key=lambda e: e.priority)

        return RoutingDecision(
            provider=selected.adapter,
            provider_id=selected.provider_id,
            model_id=model,
            strategy=strategy,
            fallback_providers=[(e.provider_id, e.adapter) for e in fallback],
        )
    
    def _route_cost_optimized(self, providers: List[ProviderEntry]) -> ProviderEntry:
        """Select cheapest provider (self-hosted preferred)."""
        # Self-hosted (vLLM, SGLang) are cheapest
        self_hosted = [p for p in providers if p.adapter.provider_type in (ProviderType.VLLM, ProviderType.SGLANG)]
        if self_hosted:
            return min(self_hosted, key=lambda p: p.priority)
        return min(providers, key=lambda p: p.priority)
    
    def _route_latency_optimized(self, providers: List[ProviderEntry]) -> ProviderEntry:
        """Select lowest latency provider."""
        with_health = [p for p in providers if p.health and p.health.latency_ms > 0]
        if with_health:
            return min(with_health, key=lambda p: p.health.latency_ms)
        return providers[0]
    
    def _route_capability_match(self, providers: List[ProviderEntry], required: Dict[str, bool]) -> ProviderEntry:
        """Select provider with best capability match."""
        # Score providers by how many required capabilities they have
        scored = []
        for p in providers:
            caps = p.adapter.capabilities
            score = sum(1 for cap, req in required.items() if req and getattr(caps, cap, False))
            scored.append((score, p))
        scored.sort(key=lambda x: (-x[0], x[1].priority))
        return scored[0][1]
    
    def _route_availability(self, providers: List[ProviderEntry]) -> ProviderEntry:
        """Select provider with highest capacity."""
        with_health = [p for p in providers if p.health and p.health.capacity_available > 0]
        if with_health:
            return max(with_health, key=lambda p: p.health.capacity_available)
        return providers[0]
    
    def _route_round_robin(self, model: str, providers: List[ProviderEntry]) -> ProviderEntry:
        """Round-robin selection."""
        counter = self.round_robin_counters[model]
        selected = providers[counter % len(providers)]
        self.round_robin_counters[model] = (counter + 1) % len(providers)
        return selected
    
    def _route_priority(self, providers: List[ProviderEntry]) -> ProviderEntry:
        """Select by priority."""
        return min(providers, key=lambda p: p.priority)
    
    async def execute_with_fallback(
        self,
        request: ChatRequest,
        decision: RoutingDecision,
    ) -> AsyncGenerator[StreamChunk, None] | ChatResponse:
        """Execute request with automatic fallback on failure."""
        last_error = None
        
        # Try primary
        try:
            result = await decision.provider.chat_completions(request)
            return result
        except Exception as e:
            last_error = e
        
        # Try fallbacks
        for fallback_id, fallback_adapter in decision.fallback_providers:
            try:
                result = await fallback_adapter.chat_completions(request)
                return result
            except Exception as e:
                last_error = e
                continue
        
        # All failed
        raise last_error or RuntimeError("All providers failed")
    
    def get_model_info(self, model: str) -> Optional[ModelInfo]:
        """Get model info from any provider that has it."""
        for provider_id in self.model_to_providers.get(model, []):
            entry = self.providers.get(provider_id)
            if entry:
                # Would need async call to list_models, return basic info
                return ModelInfo(
                    id=model,
                    display_name=model,
                    capabilities=entry.adapter.capabilities,
                    provider=provider_id,
                )
        return None
    
    def list_all_models(self) -> Dict[str, List[str]]:
        """List all models grouped by provider."""
        return {pid: entry.models for pid, entry in self.providers.items() if entry.enabled}

    async def sync_provider_models(self, provider_id: str) -> int:
        """Discover models from a provider's /models endpoint and register them.

        Only populates providers that have no statically configured models.
        Returns the number of models registered.
        """
        entry = self.providers.get(provider_id)
        if not entry or not entry.enabled:
            return 0
        if entry.models:
            return len(entry.models)

        try:
            model_infos = await asyncio.wait_for(
                entry.adapter.list_models(), timeout=15.0
            )
        except Exception:
            return 0

        model_ids = [m.id for m in model_infos if m.id]
        if not model_ids:
            return 0

        entry.models = model_ids
        for model_id in model_ids:
            if provider_id not in self.model_to_providers[model_id]:
                self.model_to_providers[model_id].append(provider_id)
                self.model_to_providers[model_id].sort(
                    key=lambda p: self.providers[p].priority
                )
        return len(model_ids)

    async def sync_all_models(self) -> Dict[str, int]:
        """Sync models for all providers that don't have static model lists."""
        results = {}
        for provider_id, entry in self.providers.items():
            if entry.enabled and not entry.models:
                results[provider_id] = await self.sync_provider_models(provider_id)
        return results


# Factory function to create router with default providers
def create_default_router(config: Dict[str, Any]) -> ModelRouter:
    """Create router with configured providers."""
    router = ModelRouter()
    
    # Self-hosted vLLM providers
    vllm_configs = config.get("vllm", {})
    
    if vllm_configs.get("glm", {}).get("enabled", False):
        adapter = GLMVLLMAdapter(vllm_configs["glm"])
        router.register_provider(
            "vllm-glm",
            adapter,
            ["glm-4-flash"],
            priority=10,
        )
    
    if vllm_configs.get("qwen", {}).get("enabled", False):
        adapter = QwenVLLMAdapter(vllm_configs["qwen"])
        router.register_provider(
            "vllm-qwen",
            adapter,
            ["qwen2.5-72b-instruct", "qwen2.5-coder-32b-instruct"],
            priority=20,
        )
    
    if vllm_configs.get("llama", {}).get("enabled", False):
        adapter = LlamaVLLMAdapter(vllm_configs["llama"])
        router.register_provider(
            "vllm-llama",
            adapter,
            ["meta-llama/Meta-Llama-3.1-70B-Instruct", "meta-llama/Meta-Llama-3.1-405B-Instruct"],
            priority=30,
        )
    
    if vllm_configs.get("nemotron", {}).get("enabled", False):
        adapter = NemotronVLLMAdapter(vllm_configs["nemotron"])
        router.register_provider(
            "vllm-nemotron",
            adapter,
            ["nvidia/Nemotron-3-Ultra"],
            priority=40,
        )
    
    # External providers
    if config.get("openrouter", {}).get("enabled", False):
        adapter = OpenRouterAdapter(config["openrouter"])
        router.register_provider(
            "openrouter",
            adapter,
            [],  # Will be populated from list_models
            priority=100,
        )
    
    if config.get("together", {}).get("enabled", False):
        adapter = TogetherAdapter(config["together"])
        router.register_provider(
            "together",
            adapter,
            [],  # Populated by sync_all_models() at startup
            priority=110,
        )

    # Generic OpenAI-compatible providers (ollama-proxy, LM Studio, vLLM, etc.)
    for custom in config.get("custom_providers", []):
        if not custom.get("enabled", True):
            continue
        name = custom.get("name", "custom")
        adapter = OpenAICompatAdapter(custom)
        router.register_provider(
            f"custom-{name}",
            adapter,
            custom.get("models", []),  # Static list, or populated by sync_all_models()
            priority=custom.get("priority", 200),
        )

    return router
