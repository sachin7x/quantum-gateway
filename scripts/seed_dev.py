"""
Seed a development user, plan, subscription, and API key.

Usage:
    DATABASE_URL=postgresql+asyncpg://quantum:dev_password@localhost:5432/quantum_gateway \
        .venv/bin/python scripts/seed_dev.py
"""

import asyncio
import os
import sys
from datetime import datetime, timedelta

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from argon2 import PasswordHasher
from sqlalchemy import select

from packages.auth.service import AuthService
from packages.database.connection import async_session_maker, init_db
from packages.database.models import Plan, Subscription, SubscriptionStatusEnum, User

ph = PasswordHasher()

DEV_EMAIL = "dev@quantum-gateway.local"
DEV_PLAN_NAME = "dev-pro"
# Models granted to the dev plan (must exist on a registered provider)
DEV_MODELS = [
    "gemini/gemini-2.5-flash",
    "groq/llama-3.3-70b-versatile",
    "deepseek/deepseek-chat",
    "openai/gpt-4o-mini",
]


async def main() -> None:
    await init_db()

    async with async_session_maker() as db:
        auth = AuthService(db)

        user = await auth.get_user_by_email(DEV_EMAIL)
        if not user:
            user = await auth.create_user(
                email=DEV_EMAIL,
                password_hash=ph.hash("dev-password"),
                name="Dev User",
            )
            print(f"created user {user.id}")
        else:
            print(f"user exists {user.id}")

        # Plan
        plan = (await db.execute(select(Plan).where(Plan.name == DEV_PLAN_NAME))).scalar_one_or_none()
        if not plan:
            plan = Plan(
                name=DEV_PLAN_NAME,
                display_name="Dev Pro",
                description="Local development plan",
                monthly_price_cents=0,
                models=DEV_MODELS,
                max_context=131072,
                max_streams=8,
            )
            db.add(plan)
            await db.flush()
            print(f"created plan {plan.id}")
        else:
            plan.models = DEV_MODELS
            print(f"plan exists {plan.id}")

        # Subscription
        sub = (await db.execute(
            select(Subscription).where(Subscription.user_id == user.id)
        )).scalar_one_or_none()
        if not sub:
            sub = Subscription(
                status=SubscriptionStatusEnum.ACTIVE,
                plan_id=plan.id,
                user_id=user.id,
                current_period_end=datetime.utcnow() + timedelta(days=365),
            )
            db.add(sub)
            print("created subscription")
        else:
            sub.status = SubscriptionStatusEnum.ACTIVE
            sub.plan_id = plan.id
            print("subscription exists, reactivated")

        # Bump user plan limits
        user = (await db.execute(select(User).where(User.id == user.id))).scalar_one()
        user.plan = DEV_PLAN_NAME
        user.max_streams = 8

        await db.commit()

        # API key (always mint a fresh one for convenience)
        _, plaintext = await auth.create_api_key(
            user_id=user.id,
            name="dev-key",
            scopes=["chat:write", "models:read", "usage:read"],
        )
        print(f"API_KEY={plaintext}")
        print(f"USER_ID={user.id}")


if __name__ == "__main__":
    asyncio.run(main())
