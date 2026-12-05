"""
FastAPI dependencies for authentication.
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import List, Optional

from fastapi import Depends, Header, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from packages.database import get_db

from .jwt import verify_token
from .keys import extract_prefix, verify_api_key
from .models import APIKey, User
from .service import AuthService


@dataclass
class AuthContext:
    """Authenticated request context: user + credential used."""

    user: User
    api_key: Optional[APIKey] = None
    scopes: List[str] = field(default_factory=list)
    auth_method: str = "jwt"  # "jwt" or "api_key"

    def has_scope(self, scope: str) -> bool:
        """Check whether the credential grants the required scope.

        JWT sessions are first-party dashboard users — they bypass key-scope
        checks and are gated by plan/model access instead.
        """
        if self.auth_method == "jwt":
            return True
        if "admin:*" in self.scopes:
            return True
        if scope in self.scopes:
            return True
        # Wildcard scopes like "chat:*" grant "chat:write"
        prefix = scope.split(":", 1)[0]
        return f"{prefix}:*" in self.scopes


async def get_auth_context(
    request: Request,
    authorization: Optional[str] = Header(None),
    db: AsyncSession = Depends(get_db),
) -> AuthContext:
    """Authenticate via JWT or API key and return full auth context."""
    if not authorization:
        raise HTTPException(status_code=401, detail="Missing authorization header")

    if not authorization.startswith("Bearer "):
        raise HTTPException(status_code=401, detail="Invalid authorization format")

    token = authorization[7:]

    if token.startswith("qg_live_"):
        return await _authenticate_api_key(token, db)
    return await _authenticate_jwt(token, db)


async def get_current_user(
    ctx: AuthContext = Depends(get_auth_context),
) -> User:
    """Get current user (JWT or API key)."""
    return ctx.user


async def get_current_api_key(
    ctx: AuthContext = Depends(get_auth_context),
) -> Optional[APIKey]:
    """Get the API key used for this request, if any."""
    return ctx.api_key


async def require_scope(scope: str):
    """Dependency factory enforcing an API-key scope."""

    async def _check(ctx: AuthContext = Depends(get_auth_context)) -> AuthContext:
        if not ctx.has_scope(scope):
            raise HTTPException(
                status_code=403,
                detail=f"Missing required scope: {scope}",
            )
        return ctx

    return _check


async def _authenticate_jwt(token: str, db: AsyncSession) -> AuthContext:
    """Authenticate using a JWT bearer token."""
    payload = verify_token(token)
    if not payload:
        raise HTTPException(status_code=401, detail="Invalid token")

    user_id = payload.get("sub")
    if not user_id:
        raise HTTPException(status_code=401, detail="Invalid token payload")

    user = await AuthService(db).get_user(user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return AuthContext(user=user, auth_method="jwt")


async def _authenticate_api_key(token: str, db: AsyncSession) -> AuthContext:
    """Authenticate using an API key; returns user + key + scopes."""
    auth_service = AuthService(db)
    prefix = extract_prefix(token)

    key = await auth_service.get_api_key_by_prefix(prefix)
    if not key:
        raise HTTPException(status_code=401, detail="Invalid API key")

    if key.revoked_at:
        raise HTTPException(status_code=401, detail="API key revoked")

    if key.expires_at and key.expires_at < datetime.utcnow():
        raise HTTPException(status_code=401, detail="API key expired")

    if not verify_api_key(token, key.hash):
        raise HTTPException(status_code=401, detail="Invalid API key")

    await auth_service.update_api_key_last_used(key.id)

    user = await auth_service.get_user(key.user_id)
    if not user:
        raise HTTPException(status_code=401, detail="User not found")

    return AuthContext(
        user=user,
        api_key=key,
        scopes=list(key.scopes or []),
        auth_method="api_key",
    )


async def require_admin(ctx: AuthContext = Depends(get_auth_context)) -> User:
    """Require admin role."""
    if str(ctx.user.role) != "admin" and getattr(ctx.user.role, "value", None) != "admin":
        raise HTTPException(status_code=403, detail="Admin access required")
    return ctx.user
