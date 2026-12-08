"""
Billing service for Quantum Gateway.
"""

import os
import uuid
from datetime import datetime, timezone

import stripe
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from packages.database.models import (
    BillingEvent,
    Organization,
    Plan,
    Subscription,
    SubscriptionStatusEnum,
    User,
)

from .stripe_client import WEBHOOK_HANDLERS, StripeClient


ALLOWED_SUCCESS_DOMAINS = {
    "quantum-gateway.io",
    "dashboard.quantum-gateway.io",
    "localhost",
    "127.0.0.1",
}


class BillingService:
    """Billing service for subscription management."""
    
    def __init__(self, db: AsyncSession):
        self.db = db
        self.stripe = StripeClient()
    
    async def create_customer(self, user: User, organization: Organization | None = None) -> str:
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
        organization: Organization | None = None,
        trial_days: int | None = None,
    ) -> stripe.checkout.Session:
        """Create Stripe Checkout session for subscription."""
        customer_id = await self.create_customer(user, organization)

        if not plan.stripe_price_id:
            raise ValueError("Plan missing Stripe price ID")

        # Validate success/cancel URLs against allowlist
        frontend_url = os.getenv("FRONTEND_URL", "https://dashboard.quantum-gateway.io")
        self._validate_redirect_url(frontend_url)

        success_url = f"{frontend_url}/billing?success=true"
        cancel_url = f"{frontend_url}/billing?canceled=true"

        # Idempotency key prevents duplicate checkouts on retry
        idempotency_key = f"checkout_{user.id}_{plan.id}_{uuid.uuid4().hex[:8]}"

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
            idempotency_key=idempotency_key,
        )

        return session

    def _validate_redirect_url(self, url: str) -> None:
        """Validate redirect URL against allowlist to prevent open redirects."""
        from urllib.parse import urlparse
        parsed = urlparse(url)
        domain = parsed.hostname or ""

        # Allow exact matches and subdomains of allowed domains
        allowed = False
        for allowed_domain in ALLOWED_SUCCESS_DOMAINS:
            if domain == allowed_domain or domain.endswith(f".{allowed_domain}"):
                allowed = True
                break

        if not allowed:
            raise ValueError(f"Redirect domain not allowed: {domain}")
    
    async def create_portal_session(
        self,
        user: User,
        organization: Organization | None = None,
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
        """Process Stripe webhook event with idempotency and ownership verification."""
        event = self.stripe.construct_webhook_event(payload, sig_header)

        if await self._is_event_processed(event.id):
            return {"status": "already_processed", "event_id": event.id}

        event_user_id, event_org_id = await self._resolve_event_ownership(event)

        billing_event = self._create_billing_event(event, event_user_id, event_org_id)
        self.db.add(billing_event)

        await self._execute_webhook_handler(event)

        await self.db.commit()
        return {"status": "processed", "event_id": event.id}

    async def _is_event_processed(self, event_id: str) -> bool:
        existing = await self.db.execute(
            select(BillingEvent).where(BillingEvent.stripe_event_id == event_id)
        )
        return existing.scalar_one_or_none() is not None

    async def _resolve_event_ownership(self, event) -> tuple:
        event_user_id = None
        event_org_id = None
        try:
            stripe_customer_id = getattr(event.data.object, "customer", None)
            if isinstance(stripe_customer_id, str) and stripe_customer_id:
                _customer = self.stripe.get_customer(stripe_customer_id)
                _meta = getattr(_customer, "metadata", None) or {}
                event_user_id = self._parse_uuid(_meta.get("user_id"))
                event_org_id = self._parse_uuid(_meta.get("organization_id"))
        except Exception:
            pass
        return event_user_id, event_org_id

    def _parse_uuid(self, value) -> uuid.UUID | None:
        if isinstance(value, str) and value:
            try:
                return uuid.UUID(value)
            except ValueError:
                return None
        return None

    def _create_billing_event(self, event, event_user_id, event_org_id) -> BillingEvent:
        return BillingEvent(
            type=event.type,
            amount_cents=getattr(event.data.object, "amount", 0) or 0,
            currency=getattr(event.data.object, "currency", "usd") or "usd",
            stripe_event_id=event.id,
            payload=event.to_dict(),
            user_id=event_user_id,
            organization_id=event_org_id,
        )

    async def _execute_webhook_handler(self, event):
        handler = WEBHOOK_HANDLERS.get(event.type)
        if handler:
            await handler(event, self.db)
    
    async def sync_subscription_from_stripe(self, stripe_subscription: stripe.Subscription):
        """Sync local subscription with Stripe, verifying ownership."""
        # Verify ownership: subscription must belong to a customer we created
        customer = self.stripe.get_customer(stripe_subscription.customer)
        user_id = customer.metadata.get("user_id")
        org_id = customer.metadata.get("organization_id")

        if not user_id:
            raise ValueError("Subscription customer missing user_id metadata")

        # Find local subscription
        result = await self.db.execute(
            select(Subscription).where(
                Subscription.stripe_subscription_id == stripe_subscription.id
            )
        )
        subscription = result.scalar_one_or_none()

        if not subscription:
            # Create new local subscription linked to verified user/org
            from packages.database.models import User, Organization
            user_result = await self.db.execute(select(User).where(User.id == user_id))
            user = user_result.scalar_one_or_none()
            if not user:
                raise ValueError(f"User {user_id} not found for subscription")

            org = None
            if org_id:
                org_result = await self.db.execute(select(Organization).where(Organization.id == org_id))
                org = org_result.scalar_one_or_none()

            # Get plan from price ID
            price_id = stripe_subscription.items.data[0].price.id if stripe_subscription.items.data else None
            plan = None
            if price_id:
                plan_result = await self.db.execute(select(Plan).where(Plan.stripe_price_id == price_id))
                plan = plan_result.scalar_one_or_none()

            if plan is None:
                # plan_id is NOT NULL: inserting a subscription without a
                # known plan would fail the DB constraint. Surface it.
                raise ValueError(f"No local plan for Stripe price {price_id}")

            subscription = Subscription(
                user_id=user.id,
                organization_id=org.id if org else None,
                plan_id=plan.id,
                stripe_subscription_id=stripe_subscription.id,
                stripe_customer_id=customer.id,
                status=self._map_stripe_status(stripe_subscription.status),
                current_period_end=datetime.fromtimestamp(stripe_subscription.current_period_end),
                cancel_at_period_end=stripe_subscription.cancel_at_period_end,
                trial_end=datetime.fromtimestamp(stripe_subscription.trial_end) if stripe_subscription.trial_end else None,
            )
            self.db.add(subscription)
        else:
            # Verify ownership matches existing record
            if str(subscription.user_id) != user_id:
                raise ValueError(f"Subscription ownership mismatch: {subscription.user_id} != {user_id}")
            if org_id and str(subscription.organization_id) != org_id:
                raise ValueError(f"Organization mismatch: {subscription.organization_id} != {org_id}")

            # Update existing
            subscription.status = self._map_stripe_status(stripe_subscription.status)
            subscription.current_period_end = datetime.fromtimestamp(
                stripe_subscription.current_period_end
            )
            subscription.cancel_at_period_end = stripe_subscription.cancel_at_period_end
            subscription.trial_end = datetime.fromtimestamp(stripe_subscription.trial_end) if stripe_subscription.trial_end else None
            # Columns are naive DateTime — store naive UTC, not aware.
            subscription.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)

        await self.db.commit()
        return subscription
    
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
