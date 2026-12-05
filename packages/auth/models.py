"""
Authentication models for Quantum Gateway.
"""

from dataclasses import dataclass, field
from typing import Optional, List
from datetime import datetime
from enum import Enum
import uuid


class Role(str, Enum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"
    SERVICE = "service"


# Alias for backwards compatibility
RoleEnum = Role


class SubscriptionStatus(str, Enum):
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
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    stripe_customer_id: Optional[str] = None


@dataclass
class User:
    email: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    name: Optional[str] = None
    password_hash: str = ""
    role: Role = Role.DEVELOPER
    email_verified: Optional[datetime] = None
    organization_id: Optional[str] = None
    organization: Optional["Organization"] = None
    max_streams: int = 1
    plan: str = "starter"
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)


@dataclass
class APIKey:
    prefix: str  # First 8 chars for identification
    hash: str    # Argon2id hash
    name: str
    user_id: str
    id: str = field(default_factory=lambda: str(uuid.uuid4()))
    scopes: List[str] = field(default_factory=lambda: ["chat:write", "models:read"])
    last_used: Optional[datetime] = None
    expires_at: Optional[datetime] = None
    revoked_at: Optional[datetime] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    user: Optional["User"] = None
    organization_id: Optional[str] = None
    organization: Optional["Organization"] = None
