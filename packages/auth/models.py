"""
Authentication models for Quantum Gateway.
"""

import uuid
from dataclasses import dataclass, field
from datetime import datetime, timezone
from enum import StrEnum
from typing import Optional


class Role(StrEnum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"
    SERVICE = "service"


# Alias for backwards compatibility
RoleEnum = Role


class SubscriptionStatus(StrEnum):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"
    INCOMPLETE = "incomplete"


@dataclass
class Organization:
    name: str
    slug: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    plan: str = "free"
    settings: dict = field(default_factory=dict)
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    stripe_customer_id: str | None = None


@dataclass
class User:
    email: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: str | None = None
    password_hash: str = ""
    role: Role = Role.DEVELOPER
    email_verified: datetime | None = None
    organization_id: str | None = None
    organization: Optional["Organization"] = None
    max_streams: int = 1
    plan: str = "starter"
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    updated_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))


@dataclass
class APIKey:
    prefix: str  # First 8 chars for identification
    hash: str    # Argon2id hash
    name: str
    user_id: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scopes: list[str] = field(default_factory=lambda: ["chat:write", "models:read"])
    last_used: datetime | None = None
    expires_at: datetime | None = None
    revoked_at: datetime | None = None
    created_at: datetime = field(default_factory=lambda: datetime.now(timezone.utc))
    user: Optional["User"] = None
    organization_id: str | None = None
    organization: Optional["Organization"] = None
