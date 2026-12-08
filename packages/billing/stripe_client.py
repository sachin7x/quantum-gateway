"""
Stripe client for Quantum Gateway billing.
"""

import os
from dataclasses import dataclass
from typing import Any

import stripe


def _get_stripe() -> stripe:
    """Lazy Stripe initialization with validation."""
    key = os.getenv("STRIPE_SECRET_KEY")
    if not key:
        raise RuntimeError("STRIPE_SECRET_KEY not configured")
    stripe.api_key = key
    return stripe


def _get_webhook_secret() -> str:
    """Get webhook secret with validation."""
    secret = os.getenv("STRIPE_WEBHOOK_SECRET")
    if not secret:
        raise RuntimeError("STRIPE_WEBHOOK_SECRET not configured")
    return secret


@dataclass
class StripePrice:
    id: str
    plan_name: str
    amount_cents: int
    currency: str
    interval: str  # month, year
    metadata: dict[str, Any]


class StripeClient:
    """Wrapper for Stripe operations."""

    @staticmethod
    def create_customer(email: str, name: str, metadata: dict[str, str]) -> stripe.Customer:
        """Create Stripe customer."""
        _get_stripe()
        return stripe.Customer.create(
            email=email,
            name=name,
            metadata=metadata,
        )

    @staticmethod
    def get_customer(customer_id: str) -> stripe.Customer:
        """Get Stripe customer."""
        _get_stripe()
        return stripe.Customer.retrieve(customer_id)

    @staticmethod
    def create_checkout_session(
        customer_id: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        metadata: dict[str, str],
        trial_days: int | None = None,
        idempotency_key: str | None = None,
    ) -> stripe.checkout.Session:
        """Create Stripe Checkout session for subscription."""
        _get_stripe()
        params = {
            "customer": customer_id,
            "mode": "subscription",
            "line_items": [{"price": price_id, "quantity": 1}],
            "success_url": success_url,
            "cancel_url": cancel_url,
            "metadata": metadata,
            "subscription_data": {
                "metadata": metadata,
            },
        }

        if trial_days:
            params["subscription_data"]["trial_period_days"] = trial_days

        if idempotency_key:
            return stripe.checkout.Session.create(**params, idempotency_key=idempotency_key)
        return stripe.checkout.Session.create(**params)

    @staticmethod
    def create_portal_session(customer_id: str, return_url: str) -> stripe.billing_portal.Session:
        """Create Stripe Customer Portal session."""
        _get_stripe()
        return stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )

    @staticmethod
    def get_subscription(subscription_id: str) -> stripe.Subscription:
        """Get Stripe subscription."""
        _get_stripe()
        return stripe.Subscription.retrieve(subscription_id)

    @staticmethod
    def cancel_subscription(subscription_id: str, at_period_end: bool = True) -> stripe.Subscription:
        """Cancel Stripe subscription (at period end by default for audit trail)."""
        _get_stripe()
        if at_period_end:
            return stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True,
            )
        else:
            # Immediate cancellation requires explicit confirmation
            return stripe.Subscription.delete(subscription_id)

    @staticmethod
    def update_subscription(subscription_id: str, **kwargs) -> stripe.Subscription:
        """Update Stripe subscription."""
        _get_stripe()
        return stripe.Subscription.modify(subscription_id, **kwargs)

    @staticmethod
    def construct_webhook_event(payload: bytes, sig_header: str) -> stripe.Event:
        """Construct and verify Stripe webhook event."""
        _get_stripe()
        return stripe.Webhook.construct_event(
            payload, sig_header, _get_webhook_secret()
        )

    @staticmethod
    def list_prices(lookup_keys: list) -> dict[str, StripePrice]:
        """List prices by lookup keys."""
        _get_stripe()
        prices = {}
        for price in stripe.Price.list(lookup_keys=lookup_keys, limit=100).auto_paging_iter():
            if price.lookup_key in lookup_keys:
                prices[price.lookup_key] = StripePrice(
                    id=price.id,
                    plan_name=price.metadata.get("plan_name", ""),
                    amount_cents=price.unit_amount or 0,
                    currency=price.currency,
                    interval=price.recurring.interval if price.recurring else "month",
                    metadata=price.metadata,
                )
        return prices


# Webhook event handlers
import structlog
from datetime import datetime, timezone

_logger = structlog.get_logger()


def _get_billing_service(db_session):
    """Lazy import to avoid circular dependency."""
    from .service import BillingService
    return BillingService(db_session)


async def handle_subscription_created(event: stripe.Event, db_session):
    """Handle subscription created event - sync to local DB."""
    sub = event.data.object
    billing_service = _get_billing_service(db_session)
    await billing_service.sync_subscription_from_stripe(sub)
    _logger.info("webhook_subscription_created", subscription_id=sub.id, customer_id=sub.customer)


async def handle_subscription_updated(event: stripe.Event, db_session):
    """Handle subscription updated event - sync to local DB."""
    sub = event.data.object
    billing_service = _get_billing_service(db_session)
    await billing_service.sync_subscription_from_stripe(sub)
    _logger.info("webhook_subscription_updated", subscription_id=sub.id, status=sub.status)


async def handle_subscription_deleted(event: stripe.Event, db_session):
    """Handle subscription deleted event - mark local as canceled."""
    sub = event.data.object
    from packages.database.models import Subscription, SubscriptionStatusEnum
    from sqlalchemy import select

    result = await db_session.execute(
        select(Subscription).where(Subscription.stripe_subscription_id == sub.id)
    )
    subscription = result.scalar_one_or_none()
    if subscription:
        subscription.status = SubscriptionStatusEnum.CANCELED
        # Columns are naive DateTime — store naive UTC, not aware.
        subscription.updated_at = datetime.now(timezone.utc).replace(tzinfo=None)
        await db_session.commit()
    _logger.info("webhook_subscription_deleted", subscription_id=sub.id)


async def handle_invoice_paid(event: stripe.Event, db_session):
    """Handle invoice paid event - record successful payment."""
    invoice = event.data.object
    _logger.info("webhook_invoice_paid", invoice_id=invoice.id, amount=invoice.amount_paid, customer=invoice.customer)


async def handle_payment_failed(event: stripe.Event, db_session):
    """Handle payment failed event - alert/record failure."""
    invoice = event.data.object
    _logger.warning("webhook_payment_failed", invoice_id=invoice.id, amount=invoice.amount_due, customer=invoice.customer, attempt_count=invoice.attempt_count)


WEBHOOK_HANDLERS = {
    "customer.subscription.created": handle_subscription_created,
    "customer.subscription.updated": handle_subscription_updated,
    "customer.subscription.deleted": handle_subscription_deleted,
    "invoice.paid": handle_invoice_paid,
    "invoice.payment_failed": handle_payment_failed,
}
