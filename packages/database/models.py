"""
Database models for Quantum Gateway.
"""

import enum
import uuid
from datetime import datetime

from sqlalchemy import JSON, Boolean, Column, DateTime, ForeignKey, Index, Integer, String, Text
from sqlalchemy import Enum as SQLEnum
from sqlalchemy.dialects.postgresql import UUID as PG_UUID
from sqlalchemy.orm import declarative_base, relationship

Base = declarative_base()


class RoleEnum(enum.StrEnum):
    ADMIN = "admin"
    DEVELOPER = "developer"
    VIEWER = "viewer"
    SERVICE = "service"


class SubscriptionStatusEnum(enum.StrEnum):
    ACTIVE = "active"
    PAST_DUE = "past_due"
    CANCELED = "canceled"
    TRIALING = "trialing"
    INCOMPLETE = "incomplete"


class ProviderTypeEnum(enum.StrEnum):
    VLLM = "vllm"
    SGLANG = "sglang"
    OPENROUTER = "openrouter"
    TOGETHER = "together"
    FIREWORKS = "fireworks"
    DEEPSEEK_API = "deepseek_api"
    ZAI_API = "zai_api"
    OLLAMA = "ollama"
    CUSTOM = "custom"


class Organization(Base):
    __tablename__ = "organizations"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(255), nullable=False)
    slug = Column(String(100), unique=True, nullable=False, index=True)
    plan = Column(String(50), default="free")
    settings = Column(JSON, default=dict)
    stripe_customer_id = Column(String(255), unique=True, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    users = relationship("User", back_populates="organization")
    api_keys = relationship("APIKey", back_populates="organization")
    subscriptions = relationship("Subscription", back_populates="organization")


class User(Base):
    __tablename__ = "users"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    email = Column(String(255), unique=True, nullable=False, index=True)
    password_hash = Column(String(255), nullable=False)
    name = Column(String(255), nullable=True)
    role = Column(SQLEnum(RoleEnum), default=RoleEnum.DEVELOPER, nullable=False)
    email_verified = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    organization_id = Column(PG_UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="users")
    
    api_keys = relationship("APIKey", back_populates="user")
    subscriptions = relationship("Subscription", back_populates="user")
    usage_records = relationship("UsageRecord", back_populates="user")
    
    # Plan limits (denormalized for quick access)
    max_streams = Column(Integer, default=1)
    plan = Column(String(50), default="starter")
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class APIKey(Base):
    __tablename__ = "api_keys"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    prefix = Column(String(20), unique=True, nullable=False, index=True)
    hash = Column(String(255), nullable=False)  # Argon2id hash
    name = Column(String(255), nullable=False)
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    scopes = Column(JSON, default=lambda: ["chat:write", "models:read"])
    last_used = Column(DateTime, nullable=True)
    expires_at = Column(DateTime, nullable=True)
    revoked_at = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user = relationship("User", back_populates="api_keys")
    organization_id = Column(PG_UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="api_keys")


class Plan(Base):
    __tablename__ = "plans"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(50), unique=True, nullable=False)
    display_name = Column(String(100), nullable=False)
    description = Column(Text, nullable=True)
    monthly_price_cents = Column(Integer, nullable=False)
    models = Column(JSON, default=list)  # List of model IDs
    max_context = Column(Integer, default=4096)
    max_streams = Column(Integer, default=1)
    features = Column(JSON, default=dict)
    stripe_price_id = Column(String(255), unique=True, nullable=True)
    is_active = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)


class Subscription(Base):
    __tablename__ = "subscriptions"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    status = Column(SQLEnum(SubscriptionStatusEnum), nullable=False)
    plan_id = Column(PG_UUID(as_uuid=True), ForeignKey("plans.id"), nullable=False)
    stripe_subscription_id = Column(String(255), unique=True, nullable=True)
    stripe_customer_id = Column(String(255), nullable=True)
    current_period_end = Column(DateTime, nullable=False)
    cancel_at_period_end = Column(Boolean, default=False)
    trial_end = Column(DateTime, nullable=True)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    user = relationship("User", back_populates="subscriptions")
    
    organization_id = Column(PG_UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization", back_populates="subscriptions")
    
    plan = relationship("Plan")


class UsageRecord(Base):
    __tablename__ = "usage_records"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    timestamp = Column(DateTime, default=datetime.utcnow, index=True)
    model_id = Column(String(100), nullable=False, index=True)
    provider_id = Column(String(100), nullable=False)
    prompt_tokens = Column(Integer, default=0)
    completion_tokens = Column(Integer, default=0)
    total_tokens = Column(Integer, default=0)
    latency_ms = Column(Integer, default=0)
    status = Column(String(50), default="success")  # success, error, timeout
    error_code = Column(String(50), nullable=True)
    request_id = Column(String(50), unique=True, nullable=False, index=True)
    
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=False, index=True)
    user = relationship("User", back_populates="usage_records")
    
    api_key_id = Column(PG_UUID(as_uuid=True), ForeignKey("api_keys.id"), nullable=True)
    api_key = relationship("APIKey")
    
    organization_id = Column(PG_UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True, index=True)
    organization = relationship("Organization")
    
    __table_args__ = (
        Index("ix_usage_records_user_timestamp", "user_id", "timestamp"),
        Index("ix_usage_records_org_timestamp", "organization_id", "timestamp"),
        Index("ix_usage_records_model_timestamp", "model_id", "timestamp"),
    )


class BillingEvent(Base):
    __tablename__ = "billing_events"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    type = Column(String(50), nullable=False)  # invoice_paid, subscription_created, etc.
    amount_cents = Column(Integer, default=0)
    currency = Column(String(3), default="USD")
    stripe_event_id = Column(String(255), unique=True, nullable=False, index=True)
    payload = Column(JSON, nullable=False)
    created_at = Column(DateTime, default=datetime.utcnow)
    
    user_id = Column(PG_UUID(as_uuid=True), ForeignKey("users.id"), nullable=True)
    user = relationship("User")
    
    organization_id = Column(PG_UUID(as_uuid=True), ForeignKey("organizations.id"), nullable=True)
    organization = relationship("Organization")


class Model(Base):
    __tablename__ = "models"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    model_id = Column(String(100), unique=True, nullable=False, index=True)  # e.g., "glm-4-flash"
    display_name = Column(String(255), nullable=False)
    capabilities = Column(JSON, nullable=False)  # streaming, vision, tools, reasoning, max_context, max_output
    pricing = Column(JSON, default=dict)  # input_per_1m, output_per_1m, tier
    is_active = Column(Boolean, default=True)
    sort_order = Column(Integer, default=0)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    provider_id = Column(PG_UUID(as_uuid=True), ForeignKey("providers.id"), nullable=False)
    provider = relationship("Provider", back_populates="models")


class Provider(Base):
    __tablename__ = "providers"
    
    id = Column(PG_UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name = Column(String(100), unique=True, nullable=False)
    type = Column(SQLEnum(ProviderTypeEnum), nullable=False)
    base_url = Column(String(500), nullable=False)
    api_key_enc = Column(Text, nullable=True)  # Encrypted API key
    config = Column(JSON, default=dict)
    is_active = Column(Boolean, default=True)
    priority = Column(Integer, default=100)
    created_at = Column(DateTime, default=datetime.utcnow)
    updated_at = Column(DateTime, default=datetime.utcnow, onupdate=datetime.utcnow)
    
    models = relationship("Model", back_populates="provider")
