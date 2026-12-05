"""
Usage tracking and concurrency control for Quantum Gateway.
"""

import redis.asyncio as redis
from typing import Optional, List
import os
import json
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from packages.database.connection import get_db
from packages.database.models import UsageRecord, User, Plan, Subscription, SubscriptionStatusEnum


# Redis connection for concurrency control
REDIS_URL = os.getenv("REDIS_URL", "redis://localhost:6379/0")
redis_client: Optional[redis.Redis] = None


async def get_redis() -> redis.Redis:
    """Get Redis client."""
    global redis_client
    if redis_client is None:
        redis_client = redis.from_url(REDIS_URL, decode_responses=True)
    return redis_client


async def check_concurrency(user_id: str, max_streams: int) -> bool:
    """
    Check and increment concurrent stream count.
    Returns True if under limit, False if limit exceeded.
    """
    r = await get_redis()
    
    key = f"streams:{user_id}"
    
    # Use Lua script for atomic check-and-increment
    lua_script = """
    local current = redis.call('GET', KEYS[1])
    if current and tonumber(current) >= tonumber(ARGV[1]) then
        return 0
    end
    local new_val = redis.call('INCR', KEYS[1])
    if new_val == 1 then
        redis.call('EXPIRE', KEYS[1], 3600)
    end
    return 1
    """
    
    result = await r.eval(lua_script, 1, key, max_streams)
    return bool(result)


async def release_concurrency(user_id: str):
    """Decrement concurrent stream count."""
    r = await get_redis()
    key = f"streams:{user_id}"
    await r.decr(key)


async def check_model_access(user_id: str, model_id: Optional[str] = None) -> bool | List[str]:
    """
    Check if user has access to a model based on their plan.
    If model_id is None, returns list of accessible model IDs.
    If model_id is provided, returns boolean.
    """
    async for db in get_db():
        # Get user with plan info
        result = await db.execute(
            select(User).where(User.id == user_id)
        )
        user = result.scalar_one_or_none()
        if not user:
            return [] if model_id is None else False
        
        # Get active subscription
        result = await db.execute(
            select(Subscription)
            .where(Subscription.user_id == user_id)
            .where(Subscription.status == SubscriptionStatusEnum.ACTIVE)
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            # Check if on free plan with limited access
            if model_id is None:
                return get_free_plan_models()
            return model_id in get_free_plan_models()
        
        # Get plan details
        result = await db.execute(
            select(Plan).where(Plan.id == subscription.plan_id)
        )
        plan = result.scalar_one_or_none()
        if not plan:
            return [] if model_id is None else False
        
        if model_id is None:
            return plan.models or []
        
        # Check if model is in plan
        return model_id in (plan.models or [])
    
    return [] if model_id is None else False


def get_free_plan_models() -> list:
    """Get models available on free plan."""
    return []  # No models on free plan by default


async def record_usage(
    user_id: str,
    api_key_id: Optional[str],
    model: str,
    provider: str,
    request: any,
    response: any,
    latency_ms: int,
    request_id: str,
):
    """Record usage for billing and analytics."""
    async for db in get_db():
        # Extract token counts from response
        prompt_tokens = 0
        completion_tokens = 0
        total_tokens = 0
        
        if hasattr(response, 'usage') and response.usage:
            prompt_tokens = response.usage.get('prompt_tokens', 0)
            completion_tokens = response.usage.get('completion_tokens', 0)
            total_tokens = response.usage.get('total_tokens', prompt_tokens + completion_tokens)
        
        status = "success"
        error_code = None
        
        if hasattr(response, 'error') and response.error:
            status = "error"
            error_code = response.error.get('code')
        
        usage = UsageRecord(
            user_id=user_id,
            api_key_id=api_key_id,
            model_id=model,
            provider_id=provider,
            prompt_tokens=prompt_tokens,
            completion_tokens=completion_tokens,
            total_tokens=total_tokens,
            latency_ms=latency_ms,
            status=status,
            error_code=error_code,
            request_id=request_id,
        )
        db.add(usage)
        await db.commit()
        
        # Also update Redis counters for real-time dashboard
        r = await get_redis()
        today = datetime.utcnow().strftime("%Y-%m-%d")
        hour = datetime.utcnow().strftime("%H")
        
        # Daily totals
        await r.hincrby(f"usage:daily:{user_id}:{today}", "requests", 1)
        await r.hincrby(f"usage:daily:{user_id}:{today}", "prompt_tokens", prompt_tokens)
        await r.hincrby(f"usage:daily:{user_id}:{today}", "completion_tokens", completion_tokens)
        
        # Hourly totals
        await r.hincrby(f"usage:hourly:{user_id}:{today}:{hour}", "requests", 1)
        
        # Model breakdown
        await r.hincrby(f"usage:model:{user_id}:{today}", model, 1)
        
        # Provider breakdown
        await r.hincrby(f"usage:provider:{user_id}:{today}", provider, 1)
