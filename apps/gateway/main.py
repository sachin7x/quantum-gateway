"""
Quantum Gateway - FastAPI application.
OpenAI-compatible and Anthropic-compatible API gateway.
"""

import asyncio
import os
import time
import uuid
from collections.abc import AsyncGenerator
from contextlib import asynccontextmanager
from typing import Any, Optional

import stripe
import structlog
from fastapi import Depends, FastAPI, Header, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import StreamingResponse
from pydantic import BaseModel

from packages.auth import AuthContext, get_auth_context
from packages.billing import BillingService, check_concurrency, check_model_access, record_usage
from packages.database import get_db, init_db
from packages.observability import setup_observability
from packages.providers.base import (
    ChatRequest,
    ChatResponse,
)
from packages.providers.router import RoutingStrategy, create_default_router

# Configure structured logging
structlog.configure(
    processors=[
        structlog.stdlib.filter_by_level,
        structlog.stdlib.add_logger_name,
        structlog.stdlib.add_log_level,
        structlog.stdlib.PositionalArgumentsFormatter(),
        structlog.processors.TimeStamper(fmt="iso"),
        structlog.processors.StackInfoRenderer(),
        structlog.processors.format_exc_info,
        structlog.processors.UnicodeDecoder(),
        structlog.processors.JSONRenderer(),
    ],
    context_class=dict,
    logger_factory=structlog.stdlib.LoggerFactory(),
    wrapper_class=structlog.stdlib.BoundLogger,
    cache_logger_on_first_use=True,
)

logger = structlog.get_logger()

# Global router instance
router: Optional = None


@asynccontextmanager
async def lifespan(app: FastAPI) -> AsyncGenerator[None, None]:
    """Application lifespan manager."""
    global router
    
    # Initialize database
    await init_db()
    
    # Load configuration
    import os
    config = {
        "vllm": {
            "glm": {
                "enabled": os.getenv("VLLM_GLM_ENABLED", "false").lower() == "true",
                "base_url": os.getenv("VLLM_GLM_URL", "http://vllm-glm:8000/v1"),
                "model_name": os.getenv("VLLM_GLM_MODEL", "glm-4-flash"),
            },
            "qwen": {
                "enabled": os.getenv("VLLM_QWEN_ENABLED", "false").lower() == "true",
                "base_url": os.getenv("VLLM_QWEN_URL", "http://vllm-qwen:8000/v1"),
                "model_name": os.getenv("VLLM_QWEN_MODEL", "qwen2.5-72b-instruct"),
            },
            "llama": {
                "enabled": os.getenv("VLLM_LLAMA_ENABLED", "false").lower() == "true",
                "base_url": os.getenv("VLLM_LLAMA_URL", "http://vllm-llama:8000/v1"),
                "model_name": os.getenv("VLLM_LLAMA_MODEL", "meta-llama/Meta-Llama-3.1-70B-Instruct"),
            },
            "nemotron": {
                "enabled": os.getenv("VLLM_NEMOTRON_ENABLED", "false").lower() == "true",
                "base_url": os.getenv("VLLM_NEMOTRON_URL", "http://vllm-nemotron:8000/v1"),
                "model_name": os.getenv("VLLM_NEMOTRON_MODEL", "nvidia/Nemotron-3-Ultra"),
            },
        },
        "openrouter": {
            "enabled": os.getenv("OPENROUTER_ENABLED", "true").lower() == "true",
            "base_url": os.getenv("OPENROUTER_URL", "https://openrouter.ai/api/v1"),
            "api_key": os.getenv("OPENROUTER_API_KEY"),
            "site_url": os.getenv("SITE_URL", "https://quantum-gateway.io"),
        },
        "together": {
            "enabled": os.getenv("TOGETHER_ENABLED", "true").lower() == "true",
            "base_url": os.getenv("TOGETHER_URL", "https://api.together.xyz/v1"),
            "api_key": os.getenv("TOGETHER_API_KEY"),
        },
        # Generic OpenAI-compatible upstreams (ollama-proxy, LM Studio, vLLM, ...)
        "custom_providers": [
            {
                "name": "ollama-proxy",
                "enabled": os.getenv("QG_PROXY_ENABLED", "true").lower() == "true",
                "base_url": os.getenv("QG_PROXY_URL", "http://localhost:11435/v1").rstrip("/"),
                "api_key": os.getenv("QG_PROXY_API_KEY") or None,
                "priority": int(os.getenv("QG_PROXY_PRIORITY", "50")),
            },
        ],
    }
    
    # Create router
    global router
    router = create_default_router(config)
    # Discover models for providers without static model lists (async, non-blocking)
    # Skip if using dummy keys
    import asyncio
    asyncio.create_task(_sync_models_async(router))
    await router.start_health_checks()
    
    # Setup observability (instrumentation only)
    setup_observability(app)
    
    logger.info("gateway_started", version="1.0.0")
    
    yield
    
    # Shutdown
    if router:
        await router.stop_health_checks()
        for entry in router.providers.values():
            await entry.adapter.close()
    
    logger.info("gateway_stopped")


async def _sync_models_async(router):
    """Sync models in background, skip dummy keys."""
    await asyncio.sleep(2)  # Let health checks start first
    try:
        synced = await router.sync_all_models()
        if synced:
            logger.info("models_synced", providers=synced)
    except Exception as e:
        logger.warning("model_sync_failed", error=str(e))


# Create FastAPI app
app = FastAPI(
    title="Quantum Gateway",
    description="OpenAI-compatible multi-provider AI inference gateway",
    version="1.0.0",
    lifespan=lifespan,
    docs_url="/docs",
    redoc_url="/redoc",
    openapi_url="/openapi.json",
)

# CORS middleware - restrictive by default, configure via env var
allowed_origins = os.getenv("CORS_ALLOWED_ORIGINS", "https://quantum-gateway.io,https://dashboard.quantum-gateway.io").split(",")
app.add_middleware(
    CORSMiddleware,
    allow_origins=allowed_origins,
    allow_credentials=True,
    allow_methods=["GET", "POST", "OPTIONS"],
    allow_headers=["*"],
    expose_headers=["X-Request-ID", "X-RateLimit-Limit", "X-RateLimit-Remaining", "X-RateLimit-Reset", "Retry-After"],
)


# Request ID middleware
@app.middleware("http")
async def add_request_id(request: Request, call_next):
    request_id = request.headers.get("X-Request-ID", f"req_{uuid.uuid4().hex[:12]}")
    request.state.request_id = request_id
    
    start_time = time.time()
    response = await call_next(request)
    process_time = time.time() - start_time
    
    response.headers["X-Request-ID"] = request_id
    response.headers["X-Process-Time"] = str(process_time)
    
    return response


# ============================================================
# Health & Readiness
# ============================================================

@app.get("/health")
async def health():
    """Liveness probe."""
    return {"status": "healthy", "service": "quantum-gateway"}


@app.get("/ready")
async def ready():
    """Readiness probe - checks provider availability."""
    if not router:
        raise HTTPException(status_code=503, detail="Router not initialized")
    
    healthy_providers = sum(
        1 for p in router.providers.values() 
        if p.enabled and not p.circuit_breaker_open and p.health and p.health.healthy
    )
    
    if healthy_providers == 0:
        raise HTTPException(status_code=503, detail="No healthy providers")
    
    return {
        "status": "ready",
        "healthy_providers": healthy_providers,
        "total_providers": len(router.providers),
    }


# ============================================================
# Models
# ============================================================

@app.get("/v1/models")
async def list_models(
    ctx: AuthContext = Depends(get_auth_context),
):
    """List available models for the authenticated user."""
    if not ctx.has_scope("models:read"):
        raise HTTPException(status_code=403, detail="Missing required scope: models:read")
    if not router:
        raise HTTPException(status_code=503, detail="Router not initialized")
    
    user = ctx.user
    # Get user's plan and accessible models
    accessible_models = await check_model_access(user.id)
    
    models = []
    for model_id in accessible_models:
        model_info = router.get_model_info(model_id)
        if model_info:
            models.append({
                "id": model_info.id,
                "object": "model",
                "created": int(time.time()),
                "owned_by": "quantum-gateway",
                "permission": [
                    "chat" if model_info.capabilities.streaming else None,
                    "vision" if model_info.capabilities.vision else None,
                    "tools" if model_info.capabilities.tools else None,
                    "reasoning" if model_info.capabilities.reasoning else None,
                ],
                "context_window": model_info.capabilities.max_context,
                "max_output_tokens": model_info.capabilities.max_output,
                "provider": model_info.provider,
                "pricing": model_info.pricing,
            })
    
    return {"object": "list", "data": [m for m in models if m]}


# ============================================================
# Chat Completions (OpenAI Compatible)
# ============================================================

class ChatCompletionRequest(BaseModel):
    """OpenAI-compatible chat completion request."""
    model: str
    messages: list
    stream: bool = False
    temperature: float = 0.7
    top_p: float = 1.0
    top_k: int | None = None
    min_p: float | None = None
    max_tokens: int | None = None
    max_completion_tokens: int | None = None
    stop: list | None = None
    presence_penalty: float = 0.0
    frequency_penalty: float = 0.0
    repetition_penalty: float = 1.0
    seed: int | None = None
    tools: list | None = None
    tool_choice: Any | None = None
    parallel_tool_calls: bool = True
    response_format: dict | None = None
    logprobs: bool = False
    top_logprobs: int | None = None
    n: int = 1
    reasoning_effort: str | None = None
    chat_template_kwargs: dict | None = None
    prompt_cache_key: str | None = None
    user: str | None = None


@app.post("/v1/chat/completions")
async def chat_completions(
    request: ChatCompletionRequest,
    http_request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    authorization: str = Header(None),
):
    """OpenAI-compatible chat completions endpoint."""
    if not ctx.has_scope("chat:write"):
        raise HTTPException(status_code=403, detail="Missing required scope: chat:write")
    if not router:
        raise HTTPException(status_code=503, detail="Router not initialized")
    
    user = ctx.user
    api_key = ctx.api_key
    request_id = http_request.state.request_id
    start_time = time.time()
    
    # Check model access
    if not await check_model_access(user.id, request.model):
        raise HTTPException(
            status_code=403,
            detail=f"Model {request.model} not available in your plan",
        )
    
    # Check concurrency limit
    if not await check_concurrency(user.id, user.max_streams):
        raise HTTPException(
            status_code=429,
            detail="Concurrent stream limit reached",
            headers={"Retry-After": "1"},
        )
    
    # Determine required capabilities from request
    required_caps = {}
    if request.tools:
        required_caps["tools"] = True
    # Check for image content in messages
    for msg in request.messages:
        if isinstance(msg.get("content"), list):
            for part in msg["content"]:
                if part.get("type") == "image_url":
                    required_caps["vision"] = True
    
    # Route to provider
    try:
        decision = router.route(
            model=request.model,
            strategy=RoutingStrategy.COST_OPTIMIZED,
            required_capabilities=required_caps,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e)) from e
    
    # Convert to normalized request
    normalized = ChatRequest(
        model=decision.model_id,
        messages=request.messages,
        stream=request.stream,
        temperature=request.temperature,
        top_p=request.top_p,
        top_k=request.top_k,
        min_p=request.min_p,
        max_tokens=request.max_tokens or request.max_completion_tokens,
        stop=request.stop,
        presence_penalty=request.presence_penalty,
        frequency_penalty=request.frequency_penalty,
        repetition_penalty=request.repetition_penalty,
        seed=request.seed,
        tools=request.tools,
        tool_choice=request.tool_choice,
        parallel_tool_calls=request.parallel_tool_calls,
        response_format=request.response_format,
        logprobs=request.logprobs,
        top_logprobs=request.top_logprobs,
        n=request.n,
        reasoning_effort=request.reasoning_effort,
        chat_template_kwargs=request.chat_template_kwargs,
        prompt_cache_key=request.prompt_cache_key,
        user=request.user or str(user.id),
    )
    
    # Execute with fallback
    try:
        result = await router.execute_with_fallback(normalized, decision)
    except Exception as e:
        logger.error("provider_error", request_id=request_id, error=str(e))
        raise HTTPException(status_code=502, detail="Provider error")
    
    # Record usage (async, non-blocking)
    asyncio.create_task(record_usage(
        user_id=str(user.id),
        api_key_id=str(api_key.id) if api_key else None,
        model=decision.model_id,
        provider=decision.provider_id,
        request=request,
        response=result,
        latency_ms=int((time.time() - start_time) * 1000),
        request_id=request_id,
    ))
    
    # Return response
    if request.stream:
        return StreamingResponse(
            _stream_response(result, request_id),
            media_type="text/event-stream",
            headers={
                "X-Request-ID": request_id,
                "Cache-Control": "no-cache",
                "Connection": "keep-alive",
            },
        )
    else:
        return _format_response(result, request_id)


async def _stream_response(
    generator,  # AsyncGenerator[StreamChunk, None]
    request_id: str,
) -> AsyncGenerator[str, None]:
    """Format streaming response as SSE."""
    async for chunk in generator:
        # Add request_id to chunk
        chunk_data = {
            "id": chunk.id,
            "object": "chat.completion.chunk",
            "created": int(time.time()),
            "model": chunk.model,
            "system_fingerprint": f"fp_{request_id[:8]}",
            "choices": chunk.choices,
        }
        if chunk.usage:
            chunk_data["usage"] = chunk.usage
        
        import json
        yield f"data: {json.dumps(chunk_data)}\n\n"
    
    yield "data: [DONE]\n\n"


def _format_response(result: ChatResponse, request_id: str) -> dict:
    """Format non-streaming response."""
    return {
        "id": result.id,
        "object": "chat.completion",
        "created": int(time.time()),
        "model": result.model,
        "system_fingerprint": f"fp_{request_id[:8]}",
        "choices": result.choices,
        "usage": result.usage,
    }


# ============================================================
# Messages (Anthropic Compatible)
# ============================================================

class MessagesRequest(BaseModel):
    """Anthropic-compatible messages request."""
    model: str
    max_tokens: int = 4096
    messages: list
    system: str | None = None
    temperature: float = 0.7
    top_p: float = 1.0
    top_k: int | None = None
    stop_sequences: list | None = None
    stream: bool = False
    tools: list | None = None
    tool_choice: dict | None = None
    metadata: dict | None = None


@app.post("/v1/messages")
async def messages(
    request: MessagesRequest,
    http_request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    anthropic_version: str = Header("2023-06-01", alias="anthropic-version"),
):
    """Anthropic-compatible messages endpoint."""
    if not ctx.has_scope("chat:write"):
        raise HTTPException(status_code=403, detail="Missing required scope: chat:write")
    if not router:
        raise HTTPException(status_code=503, detail="Router not initialized")
    
    user = ctx.user
    api_key = ctx.api_key
    request_id = http_request.state.request_id
    
    # Check model access
    if not await check_model_access(user.id, request.model):
        raise HTTPException(
            status_code=403,
            detail=f"Model {request.model} not available in your plan",
        )
    
    # Check concurrency
    if not await check_concurrency(user.id, user.max_streams):
        raise HTTPException(
            status_code=429,
            detail="Concurrent stream limit reached",
            headers={"Retry-After": "1"},
        )
    
    # Convert Anthropic format to OpenAI format
    openai_messages = []
    if request.system:
        openai_messages.append({"role": "system", "content": request.system})
    
    for msg in request.messages:
        if msg["role"] == "user":
            openai_messages.append({"role": "user", "content": msg["content"]})
        elif msg["role"] == "assistant":
            openai_messages.append({"role": "assistant", "content": msg["content"]})
    
    # Route
    try:
        decision = router.route(
            model=request.model,
            strategy=RoutingStrategy.COST_OPTIMIZED,
        )
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    
    # Execute
    normalized = ChatRequest(
        model=decision.model_id,
        messages=openai_messages,
        stream=request.stream,
        temperature=request.temperature,
        top_p=request.top_p,
        top_k=request.top_k,
        max_tokens=request.max_tokens,
        stop=request.stop_sequences,
        tools=request.tools,
    )
    
    try:
        result = await router.execute_with_fallback(normalized, decision)
    except Exception as e:
        logger.error("provider_error", request_id=request_id, error=str(e))
        raise HTTPException(status_code=502, detail="Provider error")
    
    # Record usage
    asyncio.create_task(record_usage(
        user_id=str(user.id),
        api_key_id=str(api_key.id) if api_key else None,
        model=decision.model_id,
        provider=decision.provider_id,
        request=request,
        response=result,
        latency_ms=0,  # Will be calculated
        request_id=request_id,
    ))
    
    # Format Anthropic response
    if request.stream:
        return StreamingResponse(
            _stream_anthropic_response(result, request_id),
            media_type="text/event-stream",
            headers={"X-Request-ID": request_id},
        )
    else:
        return _format_anthropic_response(result, request_id)


async def _stream_anthropic_response(
    generator,  # AsyncGenerator[StreamChunk, None]
    request_id: str,
) -> AsyncGenerator[str, None]:
    """Format streaming response as Anthropic SSE."""
    import json
    
    # Send message_start
    yield f"event: message_start\ndata: {json.dumps({'type': 'message_start', 'message': {'id': f'msg_{request_id}', 'type': 'message', 'role': 'assistant', 'content': [], 'model': '', 'stop_reason': None, 'stop_sequence': None, 'usage': {'input_tokens': 0, 'output_tokens': 0}}})}\n\n"
    
    # Send content_block_start
    yield f"event: content_block_start\ndata: {json.dumps({'type': 'content_block_start', 'index': 0, 'content_block': {'type': 'text', 'text': ''}})}\n\n"
    
    async for chunk in generator:
        if chunk.choices and chunk.choices[0].get("delta", {}).get("content"):
            text = chunk.choices[0]["delta"]["content"]
            yield f"event: content_block_delta\ndata: {json.dumps({'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text}})}\n\n"
    
    # Send content_block_stop
    yield f"event: content_block_stop\ndata: {json.dumps({'type': 'content_block_stop', 'index': 0})}\n\n"
    
    # Send message_delta with usage
    yield f"event: message_delta\ndata: {json.dumps({'type': 'message_delta', 'delta': {'stop_reason': 'end_turn', 'stop_sequence': None}, 'usage': {'input_tokens': 0, 'output_tokens': 0}})}\n\n"
    
    # Send message_stop
    yield f"event: message_stop\ndata: {json.dumps({'type': 'message_stop'})}\n\n"


def _format_anthropic_response(result: ChatResponse, request_id: str) -> dict:
    """Format response in Anthropic format."""
    content = []
    if result.choices and result.choices[0].get("message", {}).get("content"):
        content.append({
            "type": "text",
            "text": result.choices[0]["message"]["content"],
        })
    
    # Extract reasoning if present
    if result.choices and result.choices[0].get("message", {}).get("reasoning_content"):
        content.insert(0, {
            "type": "thinking",
            "thinking": result.choices[0]["message"]["reasoning_content"],
        })
    
    return {
        "id": f"msg_{request_id}",
        "type": "message",
        "role": "assistant",
        "model": result.model,
        "content": content,
        "stop_reason": "end_turn" if result.choices and result.choices[0].get("finish_reason") == "stop" else "max_tokens",
        "stop_sequence": None,
        "usage": {
            "input_tokens": result.usage.get("prompt_tokens", 0),
            "output_tokens": result.usage.get("completion_tokens", 0),
        },
    }


# ============================================================
# Metrics
# ============================================================

@app.get("/metrics")
async def metrics():
    """Prometheus metrics endpoint."""
    from prometheus_client import CONTENT_TYPE_LATEST, generate_latest
    return Response(content=generate_latest(), media_type=CONTENT_TYPE_LATEST)


# ============================================================
# Stripe Webhooks
# ============================================================

# Webhook configuration
WEBHOOK_MAX_BODY_SIZE = 1024 * 1024  # 1 MB (Stripe recommends < 5MB, we're conservative)
WEBHOOK_TIMESTAMP_TOLERANCE = int(os.getenv("STRIPE_WEBHOOK_TOLERANCE", "300"))  # 5 minutes default


async def _check_webhook_rate_limit(request: Request) -> None:
    """Rate limit webhook endpoint to prevent DoS."""
    import os
    import redis.asyncio as redis

    redis_url = os.getenv("REDIS_URL", "redis://localhost:6379/0")
    r = redis.from_url(redis_url, decode_responses=True)

    # Rate limit by IP (Stripe webhook IPs are known, but defense in depth)
    client_ip = request.client.host if request.client else "unknown"
    key = f"webhook_rate:{client_ip}"

    # 100 requests per minute per IP
    current = await r.incr(key)
    if current == 1:
        await r.expire(key, 60)

    if current > 100:
        await r.close()
        raise HTTPException(status_code=429, detail="Webhook rate limit exceeded")

    await r.close()


async def _verify_webhook_timestamp(sig_header: str) -> None:
    """Verify webhook timestamp is within tolerance to prevent replay attacks."""
    import time
    try:
        # Stripe signature format: "t=timestamp,v1=signature..."
        timestamp_str = sig_header.split("t=")[1].split(",")[0]
        timestamp = int(timestamp_str)
        now = int(time.time())
        if abs(now - timestamp) > WEBHOOK_TIMESTAMP_TOLERANCE:
            raise HTTPException(
                status_code=400,
                detail=f"Webhook timestamp outside tolerance ({WEBHOOK_TIMESTAMP_TOLERANCE}s)"
            )
    except (IndexError, ValueError):
        raise HTTPException(status_code=400, detail="Invalid stripe-signature timestamp")


@app.post("/webhooks/stripe")
async def stripe_webhook(
    request: Request,
    db=Depends(get_db),
    _rate_limit=Depends(_check_webhook_rate_limit),
):
    """Stripe webhook endpoint with signature verification, idempotency, rate limiting, and replay protection."""
    import structlog
    logger = structlog.get_logger()

    # Body size limit (prevents memory exhaustion)
    content_length = request.headers.get("content-length")
    if content_length and int(content_length) > WEBHOOK_MAX_BODY_SIZE:
        logger.warning("stripe_webhook_body_too_large", request_id=request.state.request_id, size=content_length)
        raise HTTPException(status_code=413, detail="Webhook payload too large")

    payload = await request.body()
    if len(payload) > WEBHOOK_MAX_BODY_SIZE:
        logger.warning("stripe_webhook_body_too_large", request_id=request.state.request_id, size=len(payload))
        raise HTTPException(status_code=413, detail="Webhook payload too large")

    sig_header = request.headers.get("stripe-signature")

    if not sig_header:
        logger.warning("stripe_webhook_missing_signature", request_id=request.state.request_id)
        raise HTTPException(status_code=400, detail="Missing stripe-signature header")

    # Timestamp verification (replay protection)
    await _verify_webhook_timestamp(sig_header)

    # Verify signature and construct event
    try:
        billing_service = BillingService(db)
        result = await billing_service.handle_webhook(payload, sig_header)
    except stripe.error.SignatureVerificationError as e:
        logger.warning("stripe_webhook_invalid_signature", request_id=request.state.request_id, error=str(e))
        raise HTTPException(status_code=400, detail="Invalid signature")
    except ValueError as e:
        logger.warning("stripe_webhook_validation_error", request_id=request.state.request_id, error=str(e))
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error("stripe_webhook_error", request_id=request.state.request_id, error=str(e))
        raise HTTPException(status_code=500, detail="Webhook processing failed")

    logger.info("stripe_webhook_processed", request_id=request.state.request_id, **result)
    return result


# ============================================================
# Webhook Management (Admin)
# ============================================================

@app.post("/admin/webhooks/register")
async def register_stripe_webhook(
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db=Depends(get_db),
):
    """Register or update Stripe webhook endpoint (admin only)."""
    if str(ctx.user.role) != "admin" and getattr(ctx.user.role, "value", None) != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    import structlog
    logger = structlog.get_logger()

    try:
        # Get the webhook endpoint URL
        frontend_url = os.getenv("FRONTEND_URL", "https://dashboard.quantum-gateway.io")
        webhook_url = f"{frontend_url}/webhooks/stripe"

        # List existing webhook endpoints
        existing_endpoints = stripe.WebhookEndpoint.list(limit=100)

        # Check if our endpoint already exists
        for endpoint in existing_endpoints.auto_paging_iter():
            if endpoint.url == webhook_url:
                # Update if needed
                if endpoint.status != "enabled":
                    stripe.WebhookEndpoint.modify(endpoint.id, enabled=True)
                logger.info("stripe_webhook_already_registered", endpoint_id=endpoint.id, url=webhook_url)
                return {"status": "already_registered", "endpoint_id": endpoint.id, "url": webhook_url}

        # Create new webhook endpoint
        endpoint = stripe.WebhookEndpoint.create(
            url=webhook_url,
            enabled_events=[
                "customer.subscription.created",
                "customer.subscription.updated",
                "customer.subscription.deleted",
                "invoice.paid",
                "invoice.payment_failed",
            ],
            description="Quantum Gateway billing webhook",
        )

        logger.info("stripe_webhook_registered", endpoint_id=endpoint.id, url=webhook_url)
        return {"status": "registered", "endpoint_id": endpoint.id, "url": webhook_url}

    except Exception as e:
        logger.error("stripe_webhook_registration_failed", request_id=request.state.request_id, error=str(e))
        raise HTTPException(status_code=500, detail="Webhook registration failed")


@app.delete("/admin/webhooks/unregister")
async def unregister_stripe_webhook(
    request: Request,
    ctx: AuthContext = Depends(get_auth_context),
    db=Depends(get_db),
):
    """Unregister Stripe webhook endpoint (admin only)."""
    if str(ctx.user.role) != "admin" and getattr(ctx.user.role, "value", None) != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")

    import structlog
    logger = structlog.get_logger()

    try:
        frontend_url = os.getenv("FRONTEND_URL", "https://dashboard.quantum-gateway.io")
        webhook_url = f"{frontend_url}/webhooks/stripe"

        existing_endpoints = stripe.WebhookEndpoint.list(limit=100)

        for endpoint in existing_endpoints.auto_paging_iter():
            if endpoint.url == webhook_url:
                stripe.WebhookEndpoint.delete(endpoint.id)
                logger.info("stripe_webhook_unregistered", endpoint_id=endpoint.id, url=webhook_url)
                return {"status": "unregistered", "endpoint_id": endpoint.id}

        return {"status": "not_found", "url": webhook_url}

    except Exception as e:
        logger.error("stripe_webhook_unregistration_failed", request_id=request.state.request_id, error=str(e))
        raise HTTPException(status_code=500, detail="Webhook unregistration failed")


# ============================================================
# Error Handlers
# ============================================================

@app.exception_handler(HTTPException)
async def http_exception_handler(request: Request, exc: HTTPException):
    """Format HTTP exceptions as OpenAI-compatible errors."""
    return Response(
        content=f'{{"error": {{"message": "{exc.detail}", "type": "invalid_request_error"}}, "request_id": "{request.state.request_id}"}}',
        status_code=exc.status_code,
        media_type="application/json",
        headers=exc.headers,
    )


@app.exception_handler(Exception)
async def general_exception_handler(request: Request, exc: Exception):
    """Handle unexpected errors."""
    logger.error("unhandled_error", request_id=request.state.request_id, error=str(exc))
    return Response(
        content=f'{{"error": {{"message": "Internal server error", "type": "server_error"}}, "request_id": "{request.state.request_id}"}}',
        status_code=500,
        media_type="application/json",
    )


if __name__ == "__main__":
    import uvicorn
    uvicorn.run(app, host="0.0.0.0", port=8000)
