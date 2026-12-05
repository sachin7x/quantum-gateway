"""
Base provider adapter for Quantum Gateway.
Ported and adapted from CATCH infrastructure.
"""

from abc import ABC, abstractmethod
from typing import Dict, Any, List, AsyncGenerator, Optional
from dataclasses import dataclass, field
from enum import Enum
import httpx
import json


class ProviderType(Enum):
    VLLM = "vllm"
    SGLANG = "sglang"
    OPENROUTER = "openrouter"
    TOGETHER = "together"
    FIREWORKS = "fireworks"
    DEEPSEEK_API = "deepseek_api"
    ZAI_API = "zai_api"
    OLLAMA = "ollama"
    CUSTOM = "custom"


@dataclass
class ModelCapabilities:
    """Model capability flags."""
    streaming: bool = True
    vision: bool = False
    tools: bool = False
    reasoning: bool = False
    max_context: int = 4096
    max_output: int = 4096


@dataclass
class ModelInfo:
    """Model information from provider."""
    id: str
    display_name: str
    capabilities: ModelCapabilities
    provider: str
    pricing: Dict[str, Any] = field(default_factory=dict)


@dataclass
class ProviderHealth:
    """Provider health status."""
    healthy: bool
    latency_ms: float
    error_rate: float
    capacity_available: int
    last_check: float


@dataclass
class ChatRequest:
    """Normalized chat completion request."""
    model: str
    messages: List[Dict[str, Any]]
    stream: bool = False
    temperature: float = 0.7
    top_p: float = 1.0
    top_k: Optional[int] = None
    min_p: Optional[float] = None
    max_tokens: Optional[int] = None
    stop: Optional[List[str]] = None
    presence_penalty: float = 0.0
    frequency_penalty: float = 0.0
    repetition_penalty: float = 1.0
    seed: Optional[int] = None
    tools: Optional[List[Dict]] = None
    tool_choice: Optional[Any] = None
    parallel_tool_calls: bool = True
    response_format: Optional[Dict] = None
    logprobs: bool = False
    top_logprobs: Optional[int] = None
    n: int = 1
    reasoning_effort: Optional[str] = None
    chat_template_kwargs: Optional[Dict] = None
    prompt_cache_key: Optional[str] = None
    user: Optional[str] = None


@dataclass
class ChatResponse:
    """Normalized chat completion response."""
    id: str
    model: str
    choices: List[Dict[str, Any]]
    usage: Dict[str, int]
    provider: str


@dataclass
class StreamChunk:
    """Normalized streaming chunk."""
    id: str
    model: str
    choices: List[Dict[str, Any]]
    usage: Optional[Dict[str, int]] = None


class BaseProviderAdapter(ABC):
    """Abstract base class for provider adapters."""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.base_url = config.get("base_url", "").rstrip("/")
        self.api_key = config.get("api_key")
        self.timeout = config.get("timeout", 60.0)
        self.max_retries = config.get("max_retries", 3)
        self._client: Optional[httpx.AsyncClient] = None
    
    @property
    @abstractmethod
    def provider_type(self) -> ProviderType:
        """Return provider type."""
        pass
    
    @property
    @abstractmethod
    def capabilities(self) -> ModelCapabilities:
        """Return default capabilities for this provider."""
        pass
    
    async def _get_client(self) -> httpx.AsyncClient:
        """Get or create HTTP client."""
        if self._client is None or self._client.is_closed:
            self._client = httpx.AsyncClient(
                timeout=httpx.Timeout(self.timeout),
                limits=httpx.Limits(max_connections=100, max_keepalive_connections=20),
            )
        return self._client
    
    async def close(self):
        """Close HTTP client."""
        if self._client and not self._client.is_closed:
            await self._client.aclose()
    
    def _get_headers(self) -> Dict[str, str]:
        """Get request headers."""
        headers = {
            "Content-Type": "application/json",
            "Accept": "application/json",
        }
        if self.api_key:
            headers["Authorization"] = f"Bearer {self.api_key}"
        return headers
    
    @abstractmethod
    def prepare_request(self, request: ChatRequest) -> Dict[str, Any]:
        """Transform normalized request to provider format."""
        pass
    
    @abstractmethod
    def parse_response(self, response: Dict[str, Any], model: str) -> ChatResponse:
        """Transform provider response to normalized format."""
        pass
    
    @abstractmethod
    def parse_stream_chunk(self, chunk: bytes, model: str) -> Optional[StreamChunk]:
        """Parse SSE chunk from provider."""
        pass
    
    async def chat_completions(
        self,
        request: ChatRequest,
    ) -> AsyncGenerator[StreamChunk, None] | ChatResponse:
        """Execute chat completion request."""
        prepared = self.prepare_request(request)
        client = await self._get_client()
        
        if request.stream:
            return self._stream_chat(client, prepared, request.model)
        else:
            return await self._sync_chat(client, prepared, request.model)
    
    async def _sync_chat(
        self,
        client: httpx.AsyncClient,
        prepared: Dict[str, Any],
        model: str,
    ) -> ChatResponse:
        """Execute non-streaming chat completion."""
        for attempt in range(self.max_retries):
            try:
                response = await client.post(
                    f"{self.base_url}/chat/completions",
                    json=prepared,
                    headers=self._get_headers(),
                )
                response.raise_for_status()
                return self.parse_response(response.json(), model)
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500 and attempt < self.max_retries - 1:
                    await self._backoff(attempt)
                    continue
                raise
            except httpx.RequestError as e:
                if attempt < self.max_retries - 1:
                    await self._backoff(attempt)
                    continue
                raise
    
    async def _stream_chat(
        self,
        client: httpx.AsyncClient,
        prepared: Dict[str, Any],
        model: str,
    ) -> AsyncGenerator[StreamChunk, None]:
        """Execute streaming chat completion."""
        for attempt in range(self.max_retries):
            try:
                async with client.stream(
                    "POST",
                    f"{self.base_url}/chat/completions",
                    json=prepared,
                    headers=self._get_headers(),
                ) as response:
                    response.raise_for_status()
                    async for line in response.aiter_lines():
                        if not line or line == "data: [DONE]":
                            continue
                        if line.startswith("data: "):
                            data = line[6:]
                            try:
                                chunk = json.loads(data)
                                parsed = self.parse_stream_chunk(
                                    json.dumps(chunk).encode(), model
                                )
                                if parsed:
                                    yield parsed
                            except json.JSONDecodeError:
                                continue
                    return
            except httpx.HTTPStatusError as e:
                if e.response.status_code >= 500 and attempt < self.max_retries - 1:
                    await self._backoff(attempt)
                    continue
                raise
            except httpx.RequestError as e:
                if attempt < self.max_retries - 1:
                    await self._backoff(attempt)
                    continue
                raise
    
    async def _backoff(self, attempt: int):
        """Exponential backoff."""
        import asyncio
        await asyncio.sleep(2 ** attempt * 0.1)
    
    @abstractmethod
    async def list_models(self) -> List[ModelInfo]:
        """List available models from provider."""
        pass
    
    @abstractmethod
    async def health_check(self) -> ProviderHealth:
        """Check provider health."""
        pass


class OpenAICompatibleAdapter(BaseProviderAdapter):
    """Base adapter for OpenAI-compatible providers."""
    
    def prepare_request(self, request: ChatRequest) -> Dict[str, Any]:
        """Standard OpenAI format."""
        data = {
            "model": request.model,
            "messages": request.messages,
            "stream": request.stream,
            "temperature": request.temperature,
            "top_p": request.top_p,
            "max_tokens": request.max_tokens,
        }
        
        # Optional fields
        if request.top_k is not None:
            data["top_k"] = request.top_k
        if request.min_p is not None:
            data["min_p"] = request.min_p
        if request.stop:
            data["stop"] = request.stop
        if request.presence_penalty != 0.0:
            data["presence_penalty"] = request.presence_penalty
        if request.frequency_penalty != 0.0:
            data["frequency_penalty"] = request.frequency_penalty
        if request.repetition_penalty != 1.0:
            data["repetition_penalty"] = request.repetition_penalty
        if request.seed is not None:
            data["seed"] = request.seed
        if request.tools:
            data["tools"] = request.tools
        if request.tool_choice is not None:
            data["tool_choice"] = request.tool_choice
        if request.parallel_tool_calls is not None:
            data["parallel_tool_calls"] = request.parallel_tool_calls
        if request.response_format:
            data["response_format"] = request.response_format
        if request.logprobs:
            data["logprobs"] = request.logprobs
            if request.top_logprobs:
                data["top_logprobs"] = request.top_logprobs
        if request.n != 1:
            data["n"] = request.n
        if request.reasoning_effort:
            data["reasoning_effort"] = request.reasoning_effort
        if request.chat_template_kwargs:
            data["chat_template_kwargs"] = request.chat_template_kwargs
        if request.prompt_cache_key:
            data["prompt_cache_key"] = request.prompt_cache_key
        if request.user:
            data["user"] = request.user
            
        return data
    
    def parse_response(self, response: Dict[str, Any], model: str) -> ChatResponse:
        """Parse standard OpenAI response."""
        return ChatResponse(
            id=response.get("id", f"chatcmpl-{model}"),
            model=model,
            choices=response.get("choices", []),
            usage=response.get("usage", {}),
            provider=self.provider_type.value,
        )
    
    def parse_stream_chunk(self, chunk: bytes, model: str) -> Optional[StreamChunk]:
        """Parse standard OpenAI SSE chunk."""
        try:
            data = json.loads(chunk)
            if "choices" in data:
                return StreamChunk(
                    id=data.get("id", f"chatcmpl-{model}"),
                    model=model,
                    choices=data["choices"],
                    usage=data.get("usage"),
                )
        except json.JSONDecodeError:
            pass
        return None
