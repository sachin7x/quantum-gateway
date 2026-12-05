"""
Authentication package for Quantum Gateway.
"""

from .models import User, APIKey, Organization
from .dependencies import (
    AuthContext,
    get_auth_context,
    get_current_user,
    get_current_api_key,
    require_admin,
    require_scope,
)
from .service import AuthService
from .jwt import create_access_token, create_refresh_token, decode_token, verify_token
from .keys import generate_api_key, hash_api_key, verify_api_key

__all__ = [
    "AuthContext",
    "User",
    "APIKey", 
    "Organization",
    "get_auth_context",
    "get_current_user",
    "get_current_api_key",
    "require_admin",
    "require_scope",
    "AuthService",
    "create_access_token",
    "create_refresh_token",
    "decode_token",
    "verify_token",
    "generate_api_key",
    "hash_api_key",
    "verify_api_key",
]
