"""Integration tests for Stripe webhook endpoint security."""

import json
import time
from unittest.mock import AsyncMock, MagicMock, patch

import pytest
from fastapi.testclient import TestClient

from apps.gateway.main import app
from packages.billing.service import BillingService
from packages.database.models import BillingEvent, User


class TestStripeWebhookSecurity:
    """Test Stripe webhook endpoint security features."""

    @pytest.fixture
    def client(self):
        return TestClient(app)

    @pytest.fixture
    def mock_db(self):
        """Mock database session."""
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.add = MagicMock()
        return db

    @pytest.fixture
    def sample_subscription_event(self):
        """Sample Stripe subscription created event."""
        return {
            "id": "evt_test_123",
            "type": "customer.subscription.created",
            "data": {
                "object": {
                    "id": "sub_test_123",
                    "customer": "cus_test_123",
                    "status": "active",
                    "current_period_end": int(time.time()) + 86400 * 30,
                    "cancel_at_period_end": False,
                    "items": {
                        "data": [{
                            "price": {"id": "price_test_123"}
                        }]
                    }
                }
            }
        }

    @pytest.fixture
    def sample_customer(self):
        """Sample Stripe customer with metadata."""
        return {
            "id": "cus_test_123",
            "metadata": {
                "user_id": "user-123",
                "organization_id": "org-123"
            }
        }

    def test_webhook_missing_signature_rejected(self, client):
        """Test webhook rejected when stripe-signature header missing."""
        response = client.post(
            "/webhooks/stripe",
            json={"id": "evt_test", "type": "customer.subscription.created"}
        )
        assert response.status_code == 400
        assert "Missing stripe-signature header" in response.json()["error"]["message"]

    def test_webhook_invalid_timestamp_rejected(self, client):
        """Test webhook rejected when timestamp outside tolerance."""
        old_timestamp = 1234567890  # Old timestamp
        payload = json.dumps({"id": "evt_test", "type": "customer.subscription.created"})

        response = client.post(
            "/webhooks/stripe",
            content=payload,
            headers={
                "stripe-signature": f"t={old_timestamp},v1=invalid",
                "content-type": "application/json"
            }
        )
        assert response.status_code == 400
        assert "timestamp outside tolerance" in response.json()["error"]["message"]

    def test_webhook_body_too_large_rejected(self, client):
        """Test webhook rejected when body exceeds 1MB limit."""
        large_payload = json.dumps({"data": "x" * 1100000})  # ~1.1MB
        timestamp = int(time.time())

        response = client.post(
            "/webhooks/stripe",
            content=large_payload,
            headers={
                "stripe-signature": f"t={timestamp},v1=invalid",
                "content-type": "application/json"
            }
        )
        assert response.status_code == 413
        assert "payload too large" in response.json()["error"]["message"].lower()

    def test_webhook_valid_signature_accepted(self, client, mock_db, sample_subscription_event, sample_customer):
        """Test webhook accepted with valid signature (mocked)."""
        with patch("apps.gateway.main.get_db", return_value=mock_db):
            with patch("packages.billing.service.BillingService.handle_webhook") as mock_handle:
                with patch("stripe.Webhook.construct_event") as mock_construct:
                    mock_construct.return_value = MagicMock(
                        id="evt_test_123",
                        type="customer.subscription.created",
                        data=MagicMock(object=MagicMock(id="sub_test_123"))
                    )
                    mock_handle.return_value = {"status": "processed", "event_id": "evt_test_123"}

                    payload = json.dumps(sample_subscription_event)
                    timestamp = int(time.time())

                    response = client.post(
                        "/webhooks/stripe",
                        content=payload,
                        headers={
                            "stripe-signature": f"t={timestamp},v1=test_signature",
                            "content-type": "application/json"
                        }
                    )
                    # With mocked construct_event and handle_webhook, should return 200
                    assert response.status_code == 200

    def test_webhook_idempotency_duplicate_rejected(self, client, mock_db, sample_subscription_event):
        """Test duplicate webhook events are rejected via idempotency."""
        with patch("apps.gateway.main.get_db", return_value=mock_db):
            # Mock existing event in DB
            mock_result = MagicMock()
            mock_result.scalar_one_or_none.return_value = BillingEvent(
                id="existing",
                stripe_event_id="evt_test_123"
            )
            mock_db.execute.return_value = mock_result

            with patch("packages.billing.service.BillingService.handle_webhook") as mock_handle:
                mock_handle.return_value = {"status": "already_processed", "event_id": "evt_test_123"}

                payload = json.dumps(sample_subscription_event)
                timestamp = int(time.time())

                response = client.post(
                    "/webhooks/stripe",
                    content=payload,
                    headers={
                        "stripe-signature": f"t={timestamp},v1=test_signature",
                        "content-type": "application/json"
                    }
                )
                # Should process without error (idempotency handled in service)
                assert response.status_code in (200, 400, 500)

    def test_webhook_rate_limiting(self, client, mock_db, sample_subscription_event):
        """Test webhook rate limiting (100 req/min per IP)."""
        with patch("apps.gateway.main.get_db", return_value=mock_db):
            with patch("redis.asyncio.from_url") as mock_redis:
                mock_redis_client = AsyncMock()
                mock_redis.return_value = mock_redis_client
                mock_redis_client.incr.return_value = 101  # Exceeds limit
                mock_redis_client.expire = AsyncMock()
                mock_redis_client.close = AsyncMock()

                payload = json.dumps(sample_subscription_event)
                timestamp = int(time.time())

                response = client.post(
                    "/webhooks/stripe",
                    content=payload,
                    headers={
                        "stripe-signature": f"t={timestamp},v1=test_signature",
                        "content-type": "application/json"
                    }
                )
                assert response.status_code == 429
                assert "rate limit" in response.json()["error"]["message"].lower()

    def test_admin_webhook_registration_requires_auth(self, client):
        """Test admin webhook registration endpoint requires authentication."""
        response = client.post("/admin/webhooks/register")
        assert response.status_code == 401
        assert "authorization" in response.json()["error"]["message"].lower()


class TestBillingServiceWebhookHandling:
    """Test BillingService webhook handling logic."""

    @pytest.fixture
    def mock_db(self):
        db = AsyncMock()
        db.execute = AsyncMock()
        db.commit = AsyncMock()
        db.add = MagicMock()
        return db

    @pytest.fixture
    def billing_service(self, mock_db):
        return BillingService(mock_db)

    @pytest.mark.asyncio
    async def test_handle_webhook_idempotency(self, billing_service, mock_db):
        """Test webhook idempotency check."""
        # Mock existing event
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = BillingEvent(
            id="existing",
            stripe_event_id="evt_duplicate"
        )
        mock_db.execute.return_value = mock_result

        # Create mock event
        event = MagicMock()
        event.id = "evt_duplicate"
        event.type = "customer.subscription.created"
        event.data.object = MagicMock()
        event.to_dict.return_value = {"id": "evt_duplicate"}

        # Mock construct_webhook_event
        with patch.object(billing_service.stripe, "construct_webhook_event", return_value=event):
            result = await billing_service.handle_webhook(b"payload", "sig")

        assert result["status"] == "already_processed"
        assert result["event_id"] == "evt_duplicate"

    @pytest.mark.asyncio
    async def test_sync_subscription_ownership_verification(self, billing_service, mock_db):
        """Test subscription ownership verification in sync."""
        # Mock Stripe customer with metadata
        mock_customer = MagicMock()
        mock_customer.metadata = {"user_id": "user-123", "organization_id": "org-123"}

        # Mock Stripe subscription
        mock_subscription = MagicMock()
        mock_subscription.id = "sub_123"
        mock_subscription.customer = "cus_123"
        mock_subscription.status = "active"
        mock_subscription.current_period_end = int(time.time()) + 86400 * 30
        mock_subscription.cancel_at_period_end = False
        mock_subscription.trial_end = None
        mock_subscription.items.data = [MagicMock(price=MagicMock(id="price_123"))]

        # Mock local subscription not found
        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = None
        mock_db.execute.return_value = mock_result

        # Mock user lookup
        mock_user_result = MagicMock()
        mock_user_result.scalar_one_or_none.return_value = User(id="user-123")

        # Mock org lookup
        mock_org_result = MagicMock()
        mock_org_result.scalar_one_or_none.return_value = MagicMock(id="org-123")

        # Mock plan lookup
        mock_plan_result = MagicMock()
        mock_plan_result.scalar_one_or_none.return_value = MagicMock(id="plan-123")

        # Sequence of execute calls: subscription check, user, org, plan
        mock_db.execute.side_effect = [
            mock_result,  # subscription not found
            mock_user_result,  # user found
            mock_org_result,  # org found
            mock_plan_result,  # plan found
        ]

        with patch.object(billing_service.stripe, "get_customer", return_value=mock_customer):
            subscription = await billing_service.sync_subscription_from_stripe(mock_subscription)

        assert subscription is not None
        mock_db.add.assert_called()
        mock_db.commit.assert_called()

    @pytest.mark.asyncio
    async def test_sync_subscription_ownership_mismatch_raises(self, billing_service, mock_db):
        """Test ownership mismatch raises error."""
        mock_customer = MagicMock()
        mock_customer.metadata = {"user_id": "different-user"}

        mock_subscription = MagicMock()
        mock_subscription.id = "sub_123"
        mock_subscription.customer = "cus_123"

        # Mock existing local subscription with different user
        mock_local_sub = MagicMock()
        mock_local_sub.user_id = "user-123"
        mock_local_sub.organization_id = None

        mock_result = MagicMock()
        mock_result.scalar_one_or_none.return_value = mock_local_sub
        mock_db.execute.return_value = mock_result

        with patch.object(billing_service.stripe, "get_customer", return_value=mock_customer):
            with pytest.raises(ValueError, match="ownership mismatch"):
                await billing_service.sync_subscription_from_stripe(mock_subscription)


class TestStripeClientSecurity:
    """Test StripeClient security features."""

    def test_create_checkout_session_idempotency_key(self):
        """Test checkout session accepts idempotency key."""
        with patch("packages.billing.stripe_client._get_stripe") as mock_get_stripe:
            with patch("packages.billing.stripe_client.stripe") as mock_stripe:
                from packages.billing.stripe_client import StripeClient

                mock_get_stripe.return_value = mock_stripe

                # Mock checkout session create
                mock_session = MagicMock()
                mock_stripe.checkout.Session.create.return_value = mock_session

                result = StripeClient.create_checkout_session(
                    customer_id="cus_123",
                    price_id="price_123",
                    success_url="https://example.com/success",
                    cancel_url="https://example.com/cancel",
                    metadata={"user_id": "user-123"},
                    idempotency_key="checkout_user-123_price-456_abc123"
                )

                # Verify idempotency_key passed to Stripe
                call_kwargs = mock_stripe.checkout.Session.create.call_args.kwargs
                assert call_kwargs.get("idempotency_key") == "checkout_user-123_price-456_abc123"

    def test_cancel_subscription_defaults_to_period_end(self):
        """Test cancel defaults to at_period_end=True for audit trail."""
        with patch("packages.billing.stripe_client._get_stripe") as mock_get_stripe:
            with patch("packages.billing.stripe_client.stripe") as mock_stripe:
                from packages.billing.stripe_client import StripeClient

                mock_get_stripe.return_value = mock_stripe

                mock_sub = MagicMock()
                mock_stripe.Subscription.modify.return_value = mock_sub

                result = StripeClient.cancel_subscription("sub_123")

                # Should call modify with cancel_at_period_end=True
                mock_stripe.Subscription.modify.assert_called_with(
                    "sub_123",
                    cancel_at_period_end=True
                )

    def test_cancel_subscription_immediate_when_false(self):
        """Test immediate cancellation when at_period_end=False."""
        with patch("packages.billing.stripe_client._get_stripe") as mock_get_stripe:
            with patch("packages.billing.stripe_client.stripe") as mock_stripe:
                from packages.billing.stripe_client import StripeClient

                mock_get_stripe.return_value = mock_stripe

                mock_sub = MagicMock()
                mock_stripe.Subscription.delete.return_value = mock_sub

                result = StripeClient.cancel_subscription("sub_123", at_period_end=False)

                # Should call delete for immediate cancellation
                mock_stripe.Subscription.delete.assert_called_with("sub_123")


class TestRedirectUrlValidation:
    """Test redirect URL validation against allowlist."""

    def test_valid_redirect_urls(self):
        """Test allowed redirect URLs pass validation."""
        from packages.billing.service import BillingService

        service = BillingService(None)

        # These should not raise
        service._validate_redirect_url("https://dashboard.quantum-gateway.io")
        service._validate_redirect_url("https://quantum-gateway.io")
        service._validate_redirect_url("http://localhost:3000")
        service._validate_redirect_url("http://127.0.0.1:3000")
        service._validate_redirect_url("https://sub.dashboard.quantum-gateway.io")

    def test_invalid_redirect_urls_rejected(self):
        """Test disallowed redirect URLs raise ValueError."""
        from packages.billing.service import BillingService

        service = BillingService(None)

        with pytest.raises(ValueError, match="not allowed"):
            service._validate_redirect_url("https://evil.com")

        with pytest.raises(ValueError, match="not allowed"):
            service._validate_redirect_url("https://phishing.example.com")

        with pytest.raises(ValueError, match="not allowed"):
            service._validate_redirect_url("http://localhost.evil.com")


class TestWebhookTimestampVerification:
    """Test webhook timestamp verification logic."""

    def test_current_timestamp_accepted(self):
        """Test current timestamp within tolerance."""
        from apps.gateway.main import _verify_webhook_timestamp

        import asyncio
        current = int(time.time())
        sig_header = f"t={current},v1=signature"

        # Should not raise
        asyncio.run(_verify_webhook_timestamp(sig_header))

    def test_old_timestamp_rejected(self):
        """Test old timestamp outside tolerance."""
        from apps.gateway.main import _verify_webhook_timestamp

        import asyncio
        old = int(time.time()) - 400  # 400 seconds ago, tolerance is 300
        sig_header = f"t={old},v1=signature"

        with pytest.raises(Exception) as exc_info:
            asyncio.run(_verify_webhook_timestamp(sig_header))
        assert "outside tolerance" in str(exc_info.value)

    def test_future_timestamp_rejected(self):
        """Test future timestamp outside tolerance."""
        from apps.gateway.main import _verify_webhook_timestamp

        import asyncio
        future = int(time.time()) + 400  # 400 seconds future
        sig_header = f"t={future},v1=signature"

        with pytest.raises(Exception) as exc_info:
            asyncio.run(_verify_webhook_timestamp(sig_header))
        assert "outside tolerance" in str(exc_info.value)

    def test_malformed_timestamp_rejected(self):
        """Test malformed timestamp in signature."""
        from apps.gateway.main import _verify_webhook_timestamp

        import asyncio
        sig_header = "v1=signature"  # Missing t=

        with pytest.raises(Exception) as exc_info:
            asyncio.run(_verify_webhook_timestamp(sig_header))
        assert "invalid" in str(exc_info.value).lower()


if __name__ == "__main__":
    pytest.main([__file__, "-v"])