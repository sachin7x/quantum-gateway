"""
Billing service for Quantum Gateway.
"""

import os
import stripe
from typing import Optional, List
from datetime import datetime
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, update
from sqlalchemy.orm import selectinload

from .stripe_client import StripeClient, WEBHOOK_HANDLERS
from packages.database.models import User, Organization, Subscription, Plan, SubscriptionStatusEnum, BillingEvent
from packages.auth.models import RoleEnum


class BillingService:
    """Billing service for subscription management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.stripe = StripeClient()
    
    async def create_customer(self, user: User, organization: Optional[Organization] = None) -> str:
        """Create or get Stripe customer for user/org."""
        target = organization or user
        
        if target.stripe_customer_id:
            return target.stripe_customer_id
        
        customer = self.stripe.create_customer(
            email=user.email,
            name=user.name or user.email,
            metadata={
                "user_id": str(user.id),
                "organization_id": str(organization.id) if organization else "",
            }
        )
        
        target.stripe_customer_id = customer.id
        await self.db.commit()
        
        return customer.id
    
    async def create_subscription(
        self,
        user: User,
        plan: Plan,
        organization: Optional[Organization] = None,
        trial_days: Optional[int] = None,
    ) -> stripe.checkout.Session:
        """Create Stripe Checkout session for subscription."""
        customer_id = await self.create_customer(user, organization)
        
        if not plan.stripe_price_id:
            raise ValueError("Plan missing Stripe price ID")
        
        success_url = f"{os.getenv('FRONTEND_URL', 'https://dashboard.quantum-gateway.io')}/billing?success=true"
        cancel_url = f"{os.getenv('FRONTEND_URL', 'https://dashboard.quantum-gateway.io')}/billing?canceled=true"
        
        session = self.stripe.create_checkout_session(
            customer_id=customer_id,
            price_id=plan.stripe_price_id,
            success_url=success_url,
            cancel_url=cancel_url,
            metadata={
                "user_id": str(user.id),
                "plan_id": str(plan.id),
                "organization_id": str(organization.id) if organization else "",
            },
            trial_days=trial_days,
        )
        
        return session
    
    async def create_portal_session(
        self,
        user: User,
        organization: Optional[Organization] = None,
    ) -> str:
        """Create Stripe Customer Portal session."""
        target = organization or user
        
        if not target.stripe_customer_id:
            raise ValueError("No Stripe customer found")
        
        return_url = f"{os.getenv('FRONTEND_URL', 'https://dashboard.quantum-gateway.io')}/billing"
        
        session = self.stripe.create_portal_session(
            customer_id=target.stripe_customer_id,
            return_url=return_url,
        )
        
        return session.url
    
    async def cancel_subscription(
        self,
        subscription_id: str,
        at_period_end: bool = True,
    ) -> stripe.Subscription:
        """Cancel subscription."""
        return self.stripe.cancel_subscription(subscription_id, at_period_end)
    
    async def handle_webhook(self, payload: bytes, sig_header: str):
        """Process Stripe webhook event."""
        event = self.stripe.construct_webhook_event(payload, sig_header)
        
        # Store billing event
        billing_event = BillingEvent(
            type=event.type,
            amount_cents=getattr(event.data.object, "amount", 0),
            currency=getattr(event.data.object, "currency", "usd"),
            stripe_event_id=event.id,
            payload=event.to_dict(),
        )
        self.db.add(billing_event)
        
        # Handle specific event types
        handler = WEBHOOK_HANDLERS.get(event.type)
        if handler:
            await handler(event, self.db)
        
        await self.db.commit()
    
    async def sync_subscription_from_stripe(self, stripe_subscription: stripe.Subscription):
        """Sync local subscription with Stripe."""
        # Find local subscription
        result = await self.db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_subscription.id
            )
        )
        subscription = result.scalar_one_or_none()
        
        if not subscription:
            # Create new local subscription
            # This would need customer lookup to find user/org
            pass
        else:
            # Update existing
            subscription.status = self._map_stripe_status(stripe_subscription.status)
            subscription.current_period_end = datetime.fromtimestamp(
                stripe_subscription.current_period_end
            )
            subscription.cancel_at_period_end = stripe_subscription.cancel_at_period_end
            subscription.updated_at = datetime.utcnow()
            await self.db.commit()
    
    def _map_stripe_status(self, stripe_status: str) -> SubscriptionStatusEnum:
        """Map Stripe subscription status to local enum."""
        mapping = {
            "active": SubscriptionStatusEnum.ACTIVE,
            "past_due": SubscriptionStatusEnum.PAST_DUE,
            "canceled": SubscriptionStatusEnum.CANCELED,
            "trialing": SubscriptionStatusEnum.TRIALING,
            "incomplete": SubscriptionStatusEnum.INCOMPLETE,
            "incomplete_expired": SubscriptionStatusEnum.CANCELED,
            "unpaid": SubscriptionStatusEnum.PAST_DUE,
        }
        return mapping.get(stripe_status, SubscriptionStatusEnum.INCOMPLETE)
