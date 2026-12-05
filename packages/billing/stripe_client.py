"""
Stripe client for Quantum Gateway billing.
"""

import os
import stripe
from typing import Optional, Dict, Any
from dataclasses import dataclass


# Initialize Stripe
stripe.api_key = os.getenv("STRIPE_SECRET_KEY")
STRIPE_WEBHOOK_SECRET = os.getenv("STRIPE_WEBHOOK_SECRET")


@dataclass
class StripePrice:
    id: str
    plan_name: str
    amount_cents: int
    currency: str
    interval: str  # month, year
    metadata: Dict[str, Any]


class StripeClient:
    """Wrapper for Stripe operations."""
    
    @staticmethod
    def create_customer(email: str, name: str, metadata: Dict[str, str]) -> stripe.Customer:
        """Create Stripe customer."""
        return stripe.Customer.create(
            email=email,
            name=name,
            metadata=metadata,
        )
    
    @staticmethod
    def get_customer(customer_id: str) -> stripe.Customer:
        """Get Stripe customer."""
        return stripe.Customer.retrieve(customer_id)
    
    @staticmethod
    def create_checkout_session(
        customer_id: str,
        price_id: str,
        success_url: str,
        cancel_url: str,
        metadata: Dict[str, str],
        trial_days: Optional[int] = None,
    ) -> stripe.checkout.Session:
        """Create Stripe Checkout session for subscription."""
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
        
        return stripe.checkout.Session.create(**params)
    
    @staticmethod
    def create_portal_session(customer_id: str, return_url: str) -> stripe.billing_portal.Session:
        """Create Stripe Customer Portal session."""
        return stripe.billing_portal.Session.create(
            customer=customer_id,
            return_url=return_url,
        )
    
    @staticmethod
    def get_subscription(subscription_id: str) -> stripe.Subscription:
        """Get Stripe subscription."""
        return stripe.Subscription.retrieve(subscription_id)
    
    @staticmethod
    def cancel_subscription(subscription_id: str, at_period_end: bool = True) -> stripe.Subscription:
        """Cancel Stripe subscription."""
        if at_period_end:
            return stripe.Subscription.modify(
                subscription_id,
                cancel_at_period_end=True,
            )
        else:
            return stripe.Subscription.delete(subscription_id)
    
    @staticmethod
    def update_subscription(subscription_id: str, **kwargs) -> stripe.Subscription:
        """Update Stripe subscription."""
        return stripe.Subscription.modify(subscription_id, **kwargs)
    
    @staticmethod
    def construct_webhook_event(payload: bytes, sig_header: str) -> stripe.Event:
        """Construct and verify Stripe webhook event."""
        return stripe.Webhook.construct_event(
            payload, sig_header, STRIPE_WEBHOOK_SECRET
        )
    
    @staticmethod
    def list_prices(lookup_keys: list) -> Dict[str, StripePrice]:
        """List prices by lookup keys."""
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
async def handle_subscription_created(event: stripe.Event, db_session):
    """Handle subscription created event."""
    subscription = event.data.object
    # Update local subscription record
    pass


async def handle_subscription_updated(event: stripe.Event, db_session):
    """Handle subscription updated event."""
    subscription = event.data.object
    # Update local subscription record
    pass


async def handle_subscription_deleted(event: stripe.Event, db_session):
    """Handle subscription deleted event."""
    subscription = event.data.object
    # Update local subscription record
    pass


async def handle_invoice_paid(event: stripe.Event, db_session):
    """Handle invoice paid event."""
    invoice = event.data.object
    # Record billing event
    pass


async def handle_payment_failed(event: stripe.Event, db_session):
    """Handle payment failed event."""
    invoice = event.data.object
    # Handle failed payment
    pass


WEBHOOK_HANDLERS = {
    "customer.subscription.created": handle_subscription_created,
    "customer.subscription.updated": handle_subscription_updated,
    "customer.subscription.deleted": handle_subscription_deleted,
    "invoice.paid": handle_invoice_paid,
    "invoice.payment_failed": handle_payment_failed,
}
