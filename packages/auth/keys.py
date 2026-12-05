"""
API Key handling for Quantum Gateway.
"""

import os
import secrets
import hashlib
import hmac
from argon2 import PasswordHasher
from typing import Tuple


# Argon2id hasher for API keys
ph = PasswordHasher(
    time_cost=3,
    memory_cost=65536,  # 64 MB
    parallelism=4,
    hash_len=32,
    salt_len=16,
)


def generate_api_key() -> Tuple[str, str]:
    """
    Generate a new API key.
    Returns: (plaintext_key, key_prefix)
    """
    # Generate 32 bytes of entropy
    entropy = secrets.token_bytes(32)
    
    # Create key: qg_live_<base64url_entropy>_<hmac_signature>
    key_body = secrets.token_urlsafe(24)  # 24 chars = ~144 bits
    
    # HMAC signature for verification
    secret = os.getenv("API_KEY_HMAC_SECRET", "dev-secret-change-in-production")
    signature = hmac.new(
        secret.encode(),
        key_body.encode(),
        hashlib.sha256
    ).digest()
    sig_b64 = secrets.token_urlsafe(16)  # Use URL-safe base64
    
    # Actually use proper HMAC for signature
    signature = hmac.new(
        secret.encode(),
        key_body.encode(),
        hashlib.sha256
    ).hexdigest()[:16]
    
    plaintext = f"qg_live_{key_body}_{signature}"
    prefix = plaintext[:20]  # qg_live_ + first 12 chars
    
    return plaintext, prefix


def hash_api_key(plaintext_key: str) -> str:
    """Hash API key using Argon2id."""
    return ph.hash(plaintext_key)


def verify_api_key(plaintext_key: str, hashed_key: str) -> bool:
    """Verify API key against hash."""
    try:
        return ph.verify(hashed_key, plaintext_key)
    except Exception:
        return False


def extract_prefix(plaintext_key: str) -> str:
    """Extract prefix from API key for identification."""
    if plaintext_key.startswith("qg_live_"):
        return plaintext_key[:20]
    return plaintext_key[:8]


# Key scopes
VALID_SCOPES = {
    "chat:write",
    "models:read",
    "usage:read",
    "billing:read",
    "keys:write",
    "keys:read",
    "admin:users",
    "admin:organizations",
    "admin:providers",
    "admin:billing",
    "admin:*",
}

DEFAULT_SCOPES = ["chat:write", "models:read"]

ADMIN_SCOPES = ["admin:*"]
