"""Supabase JWT verification and the reusable current-user dependency.

Authentication is owned by Supabase Auth. This module only:
  1. reads the ``Authorization: Bearer <access token>`` header,
  2. verifies the JWT signature against the project's public JWKS (with an
     optional HS256 fallback for legacy symmetric-signing projects),
  3. validates the ``exp`` / ``aud`` / ``iss`` claims and extracts the
     Supabase user UUID from ``sub``,
  4. loads the corresponding application profile from ``public.users``.

The backend never handles passwords, sessions, or refresh tokens.
"""

import logging
import threading
from typing import Annotated, Any
from uuid import UUID

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer

from app.core.config import settings
from app.database.session import SessionDep
from app.models.user import User

logger = logging.getLogger(__name__)

# Algorithm families the project's signing keys can use (JWKS path).
_ASYMMETRIC_ALGORITHMS = {"RS256", "RS384", "RS512", "ES256", "ES384", "EdDSA"}

bearer_scheme = HTTPBearer(
    auto_error=False,
    description="Supabase access token (JWT)",
)

_jwks_client: jwt.PyJWKClient | None = None
_jwks_client_lock = threading.Lock()


def _get_jwks_client() -> jwt.PyJWKClient:
    """Return a process-wide JWKS client for the configured Supabase project.

    The client caches the key set and per-``kid`` keys, refreshing them on a
    lifespan, so signing-key rotation is picked up automatically.
    """
    global _jwks_client
    if _jwks_client is None:
        with _jwks_client_lock:
            if _jwks_client is None:
                jwks_url = settings.supabase_auth_url.rstrip("/") + "/.well-known/jwks.json"
                _jwks_client = jwt.PyJWKClient(
                    jwks_url,
                    cache_keys=True,
                    cache_jwk_set=True,
                    lifespan=300,
                    timeout=10,
                )
    return _jwks_client


def verify_supabase_token(token: str) -> dict[str, Any]:
    """Verify a Supabase access token and return its claims.

    Raises ``jwt.InvalidTokenError`` (or a subclass) on any failure.
    """
    unverified_header = jwt.get_unverified_header(token)
    alg = (unverified_header.get("alg") or "").upper()

    verify_options = {
        "audience": settings.supabase_jwt_audience,
        "issuer": settings.supabase_auth_url.rstrip("/"),
        "options": {"require": ["exp", "sub"]},
    }

    if alg in _ASYMMETRIC_ALGORITHMS:
        signing_key = _get_jwks_client().get_signing_key_from_jwt(token)
        return jwt.decode(token, signing_key.key, algorithms=[alg], **verify_options)

    if alg == "HS256":
        if not settings.supabase_jwt_secret:
            raise jwt.InvalidTokenError(
                "HS256 token received but SUPABASE_JWT_SECRET is not configured"
            )
        return jwt.decode(token, settings.supabase_jwt_secret, algorithms=["HS256"], **verify_options)

    raise jwt.InvalidTokenError(f"Unsupported JWT algorithm: {alg!r}")


def _unauthorized(detail: str) -> HTTPException:
    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={"WWW-Authenticate": "Bearer"},
    )


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer_scheme)],
    session: SessionDep,
) -> User:
    """Resolve the authenticated user from the Bearer access token.

    Returns the ``User`` row from ``public.users``, or raises HTTP 401.
    """
    if credentials is None or credentials.scheme.lower() != "bearer":
        raise _unauthorized("Not authenticated")

    try:
        payload = verify_supabase_token(credentials.credentials)
    except jwt.ExpiredSignatureError:
        raise _unauthorized("Token has expired") from None
    except jwt.InvalidTokenError:
        raise _unauthorized("Invalid or malformed token") from None

    try:
        user_id = UUID(payload["sub"])
    except (KeyError, ValueError):
        raise _unauthorized("Invalid or malformed token") from None

    user = session.get(User, user_id)
    if user is None:
        raise _unauthorized("Authenticated user has no application profile")

    return user


CurrentUserDep = Annotated[User, Depends(get_current_user)]
