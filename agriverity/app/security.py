"""Authentication, RBAC, tenant isolation, rate-limiting, and idempotency controls.

Implements:
- Salted PBKDF2-HMAC-SHA256 password hashing (zero external C-extension issues)
- RFC 7519 HS256 JWT access tokens with JTI revocation support
- Organisation/tenant boundary checks and role-based access control
- Development demo header fallback ONLY when AUTH_ENABLED=false
- Sliding-window rate limiting and OWASP security headers
"""
from __future__ import annotations

import base64
import hashlib
import hmac
import json
import secrets
import time
import uuid
from collections import defaultdict, deque
from datetime import datetime, timezone
from typing import Any, Callable, Optional

from fastapi import Depends, Header, HTTPException, Request
from starlette.middleware.base import BaseHTTPMiddleware

from .config import get_settings
from .db import connect, transaction

ROLES = (
    "viewer",
    "field_officer",
    "analyst",
    "project_manager",
    "funder",
    "reviewer",
    "admin",
)

ROLE_HIERARCHY = {
    "viewer": 10,
    "field_officer": 20,
    "analyst": 30,
    "project_manager": 40,
    "funder": 45,
    "reviewer": 50,
    "admin": 100,
}


def _b64url_encode(raw: bytes) -> str:
    return base64.urlsafe_b64encode(raw).rstrip(b"=").decode("ascii")


def _b64url_decode(data: str) -> bytes:
    padding = "=" * (-len(data) % 4)
    return base64.urlsafe_b64decode(data + padding)


def hash_password(password: str) -> str:
    salt = secrets.token_bytes(16)
    iterations = 200_000
    dk = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${_b64url_encode(salt)}${_b64url_encode(dk)}"


def verify_password(password: str, stored_hash: str) -> bool:
    try:
        scheme, iter_s, salt_b64, hash_b64 = stored_hash.split("$", 3)
        if scheme != "pbkdf2_sha256":
            return False
        salt = _b64url_decode(salt_b64)
        expected = _b64url_decode(hash_b64)
        actual = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, int(iter_s))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False


def create_access_token(user: dict[str, Any]) -> dict[str, Any]:
    settings = get_settings()
    now = int(time.time())
    exp = now + settings.jwt_exp_minutes * 60
    jti = str(uuid.uuid4())
    header = {"alg": "HS256", "typ": "JWT"}
    payload = {
        "sub": str(user["id"]),
        "email": user["email"],
        "name": user["full_name"],
        "role": user["role"],
        "org_id": user.get("org_id"),
        "stellar_address": user.get("stellar_address", ""),
        "jti": jti,
        "iat": now,
        "exp": exp,
    }
    h_b64 = _b64url_encode(json.dumps(header, separators=(",", ":")).encode("utf-8"))
    p_b64 = _b64url_encode(json.dumps(payload, separators=(",", ":")).encode("utf-8"))
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    sig = hmac.new(settings.jwt_secret.encode("utf-8"), signing_input, hashlib.sha256).digest()
    token = f"{h_b64}.{p_b64}.{_b64url_encode(sig)}"
    return {"access_token": token, "token_type": "bearer", "expires_at": exp, "jti": jti}


def decode_access_token(token: str) -> dict[str, Any]:
    settings = get_settings()
    parts = token.split(".")
    if len(parts) != 3:
        raise HTTPException(401, "Malformed bearer token")
    h_b64, p_b64, sig_b64 = parts
    signing_input = f"{h_b64}.{p_b64}".encode("ascii")
    expected_sig = hmac.new(
        settings.jwt_secret.encode("utf-8"), signing_input, hashlib.sha256
    ).digest()
    if not hmac.compare_digest(_b64url_decode(sig_b64), expected_sig):
        raise HTTPException(401, "Invalid token signature")
    payload = json.loads(_b64url_decode(p_b64))
    if payload.get("exp", 0) < int(time.time()):
        raise HTTPException(401, "Token expired")
    with connect() as c:
        revoked = c.execute(
            "SELECT 1 FROM revoked_tokens WHERE jti=?", (payload.get("jti", ""),)
        ).fetchone()
    if revoked:
        raise HTTPException(401, "Token has been revoked")
    return payload


def revoke_token(jti: str) -> None:
    ts = datetime.now(timezone.utc).isoformat()
    with transaction() as c:
        c.execute(
            "INSERT OR IGNORE INTO revoked_tokens(jti, revoked_at) VALUES(?, ?)",
            (jti, ts),
        )


def current_actor(
    authorization: Optional[str] = Header(default=None),
    x_actor: str = Header(default="local-user"),
    x_role: str = Header(default="admin"),
    x_org_id: Optional[int] = Header(default=None),
) -> dict[str, Any]:
    """Resolves authenticated user via Bearer JWT, or local demo headers when AUTH_ENABLED=false."""
    settings = get_settings()
    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        payload = decode_access_token(token)
        return {
            "id": payload["email"],
            "user_id": int(payload["sub"]),
            "name": payload.get("name", payload["email"]),
            "role": payload["role"],
            "org_id": payload.get("org_id"),
            "stellar_address": payload.get("stellar_address", ""),
            "jti": payload.get("jti", ""),
            "authenticated": True,
        }

    if settings.auth_enabled:
        raise HTTPException(401, "Authentication required. Provide Authorization: Bearer <token>.")

    safe_role = x_role[:40] if x_role in ROLES else "analyst"
    return {
        "id": x_actor[:100],
        "user_id": None,
        "name": x_actor[:100],
        "role": safe_role,
        "org_id": x_org_id,
        "stellar_address": "",
        "jti": "",
        "authenticated": False,
    }


def require_roles(*allowed_roles: str) -> Callable:
    def dependency(user: dict[str, Any] = Depends(current_actor)) -> dict[str, Any]:
        if user["role"] not in allowed_roles:
            raise HTTPException(
                403,
                f"Insufficient permissions: role '{user['role']}' is not in {list(allowed_roles)}.",
            )
        return user

    return dependency


def enforce_tenant_access(user: dict[str, Any], resource_org_id: Optional[int]) -> None:
    """Enforces organisation-level tenant isolation for non-admin authenticated users."""
    if user["role"] == "admin":
        return
    if resource_org_id is None or user.get("org_id") is None:
        return
    if int(user["org_id"]) != int(resource_org_id):
        raise HTTPException(
            403, "Tenant isolation violation: resource belongs to another organisation."
        )


def check_idempotency(key: Optional[str]) -> Optional[dict[str, Any]]:
    if not key:
        return None
    with connect() as c:
        row = c.execute("SELECT status_code, response FROM idempotency WHERE key=?", (key,)).fetchone()
    if row:
        return {"status_code": row["status_code"], "response": json.loads(row["response"])}
    return None


def store_idempotency(key: Optional[str], method: str, path: str, status_code: int, payload: Any) -> None:
    if not key:
        return
    ts = datetime.now(timezone.utc).isoformat()
    with transaction() as c:
        c.execute(
            "INSERT OR IGNORE INTO idempotency(key, method, path, status_code, response, created_at) "
            "VALUES(?, ?, ?, ?, ?, ?)",
            (key[:128], method, path, status_code, json.dumps(payload, default=str), ts),
        )


class SecurityAndRateLimitMiddleware(BaseHTTPMiddleware):
    """Applies OWASP security headers and per-client sliding-window rate limits."""

    def __init__(self, app, rate_limit_per_minute: int = 300):
        super().__init__(app)
        self.limit = rate_limit_per_minute
        self._hits: dict[str, deque[float]] = defaultdict(deque)

    async def dispatch(self, request: Request, call_next):
        client_ip = request.client.host if request.client else "local"
        now = time.monotonic()
        bucket = self._hits[client_ip]
        while bucket and now - bucket[0] > 60.0:
            bucket.popleft()
        if len(bucket) >= self.limit and not request.url.path.startswith("/static"):
            from fastapi.responses import JSONResponse

            return JSONResponse(
                status_code=429,
                content={"detail": "Rate limit exceeded. Retry shortly."},
            )
        bucket.append(now)

        response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "camera=(), microphone=(), geolocation=(self)"
        response.headers["Content-Security-Policy"] = (
            "default-src 'self'; "
            "script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; "
            "img-src 'self' data: blob:; "
            "connect-src 'self' https://soroban-testnet.stellar.org https://horizon-testnet.stellar.org;"
        )
        return response
