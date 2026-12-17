"""Stateless HS256 JWT authentication and multi-tenant context resolution."""

from __future__ import annotations

import base64
import hashlib
import hmac
import json
import time
from dataclasses import dataclass

from fastapi import Header, HTTPException

from gst_copilot.config import get_settings


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(raw: str) -> bytes:
    padding = "=" * (-len(raw) % 4)
    return base64.urlsafe_b64decode((raw + padding).encode("ascii"))


@dataclass(frozen=True, slots=True)
class TenantContext:
    """Authenticated tenant scope propagated to PostgreSQL RLS, Qdrant, and Redis."""

    tenant_id: str
    role: str = "practitioner"
    subject: str = "anonymous"


def create_access_token(
    tenant_id: str,
    role: str = "practitioner",
    subject: str = "demo-user",
    secret: str | None = None,
    ttl_seconds: int = 86400,
) -> str:
    """Mint a signed HS256 JWT embedding tenant_id and role."""
    key = (secret or get_settings().jwt_secret).encode("utf-8")
    now = int(time.time())
    header = _b64url_encode(json.dumps({"alg": "HS256", "typ": "JWT"}).encode("utf-8"))
    payload = _b64url_encode(
        json.dumps(
            {
                "sub": subject,
                "tenant_id": tenant_id,
                "role": role,
                "iat": now,
                "exp": now + ttl_seconds,
            }
        ).encode("utf-8")
    )
    signing_input = f"{header}.{payload}".encode("ascii")
    sig = _b64url_encode(hmac.new(key, signing_input, hashlib.sha256).digest())
    return f"{header}.{payload}.{sig}"


def verify_access_token(token: str, secret: str | None = None) -> TenantContext:
    """Verify HS256 JWT signature and expiration, returning TenantContext."""
    parts = token.split(".")
    if len(parts) != 3:
        raise ValueError("Malformed JWT")
    header_b64, payload_b64, sig_b64 = parts
    key = (secret or get_settings().jwt_secret).encode("utf-8")
    expected_sig = _b64url_encode(
        hmac.new(key, f"{header_b64}.{payload_b64}".encode("ascii"), hashlib.sha256).digest()
    )
    if not hmac.compare_digest(sig_b64, expected_sig):
        raise ValueError("Invalid JWT signature")

    claims = json.loads(_b64url_decode(payload_b64).decode("utf-8"))
    exp = int(claims.get("exp", 0))
    if exp < int(time.time()):
        raise ValueError("JWT expired")

    tenant_id = str(claims.get("tenant_id", "")).strip()
    if not tenant_id:
        raise ValueError("JWT missing tenant_id")

    return TenantContext(
        tenant_id=tenant_id,
        role=str(claims.get("role", "practitioner")),
        subject=str(claims.get("sub", "user")),
    )


async def get_tenant_context(
    authorization: str | None = Header(default=None),
    x_tenant_id: str | None = Header(default=None),
) -> TenantContext:
    """Resolve TenantContext from Bearer JWT (enforced when AUTH_REQUIRED=true)."""
    settings = get_settings()

    if authorization and authorization.lower().startswith("bearer "):
        token = authorization.split(" ", 1)[1].strip()
        try:
            return verify_access_token(token, secret=settings.jwt_secret)
        except Exception as exc:
            raise HTTPException(status_code=401, detail=f"Invalid bearer token: {exc}") from exc

    if settings.auth_required:
        raise HTTPException(status_code=401, detail="Bearer token required")

    if x_tenant_id and x_tenant_id.strip():
        clean = "".join(c for c in x_tenant_id.strip() if c.isalnum() or c in ("_", "-"))[:64]
        return TenantContext(tenant_id=clean or "public", role="dev_header", subject="dev")

    return TenantContext(tenant_id="public", role="public_reader", subject="anonymous")
