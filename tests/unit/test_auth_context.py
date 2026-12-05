"""Tests for AuthContext scope logic (no DB required)."""

from packages.auth.dependencies import AuthContext
from packages.auth.models import User


def _ctx(scopes):
    return AuthContext(user=User(email="t@t.dev"), scopes=scopes, auth_method="api_key")


def test_exact_scope_match():
    ctx = _ctx(["chat:write", "models:read"])
    assert ctx.has_scope("chat:write")
    assert ctx.has_scope("models:read")
    assert not ctx.has_scope("usage:read")


def test_admin_wildcard_grants_everything():
    ctx = _ctx(["admin:*"])
    assert ctx.has_scope("chat:write")
    assert ctx.has_scope("billing:read")
    assert ctx.has_scope("admin:users")


def test_prefix_wildcard():
    ctx = _ctx(["chat:*"])
    assert ctx.has_scope("chat:write")
    assert not ctx.has_scope("models:read")


def test_empty_scopes_deny_all():
    ctx = _ctx([])
    assert not ctx.has_scope("chat:write")


def test_jwt_context_bypasses_scope_checks():
    ctx = AuthContext(user=User(email="t@t.dev"), auth_method="jwt")
    assert ctx.auth_method == "jwt"
    assert ctx.api_key is None
    assert ctx.has_scope("chat:write")
    assert ctx.has_scope("admin:users")
