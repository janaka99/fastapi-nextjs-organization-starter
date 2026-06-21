"""
Security helpers: password hashing (argon2) + JWT creation/verification +
raw-token hashing for refresh tokens / invites / email verification links.

DESIGN NOTES (read before touching this file):

1. Two distinct JWT "kinds": access vs refresh. Both are signed the same
   way, but we bake a `token_use` claim ("access" | "refresh") into the
   payload. The dependency that reads incoming tokens (Step 3) checks this
   claim explicitly — a refresh token presented where an access token is
   expected gets rejected, and vice versa. Without this, a leaked
   long-lived refresh token could just be used directly as an access token.

2. Two distinct subject "kinds": user vs platform_admin, via a `sub_type`
   claim. This keeps the two trust boundaries from Part B (regular users
   vs your internal superusers) separate all the way through to JWT
   verification — a platform-admin-only route checks sub_type == "platform_admin"
   and a normal user's token will never satisfy that, even if someone
   tampered with the user_id.

3. Refresh tokens, email verification tokens, and invite tokens are all
   "opaque" random strings (not JWTs) that we store HASHED in the DB
   (RefreshToken.token_hash, EmailVerification.token_hash, etc — see
   Part B models). We hash with SHA-256 here, NOT argon2 — argon2 is
   deliberately slow (that's the point, for passwords), but these tokens
   are already high-entropy random strings, not human-guessable, so a
   fast cryptographic hash is the right tool and keeps refresh-token
   lookups cheap on every request.
"""

import hashlib
import secrets
from datetime import datetime, timedelta, timezone
from typing import Any, Literal

from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError
from jose import JWTError, jwt

from app.core.config import get_settings

_hasher = PasswordHasher()
settings = get_settings()


# ---------------------------------------------------------------------------
# Password hashing (unchanged from Part B)
# ---------------------------------------------------------------------------


def hash_password(plain_password: str) -> str:
    return _hasher.hash(plain_password)


def verify_password(plain_password: str, password_hash: str) -> bool:
    try:
        return _hasher.verify(password_hash, plain_password)
    except VerifyMismatchError:
        return False


# ---------------------------------------------------------------------------
# Opaque random tokens (refresh tokens, email verification, invites)
# ---------------------------------------------------------------------------


def generate_raw_token() -> str:
    """A high-entropy random string. This is what goes in the cookie / email
    link. We NEVER store this raw value in the DB — only its hash (below)."""
    return secrets.token_urlsafe(48)


def hash_raw_token(raw_token: str) -> str:
    """Fast, deterministic hash for lookup. SHA-256 is correct here (not
    argon2) because the input is already random/high-entropy — we're not
    defending against guessing, just avoiding storing the literal secret."""
    return hashlib.sha256(raw_token.encode("utf-8")).hexdigest()


# ---------------------------------------------------------------------------
# JWTs (access + refresh)
# ---------------------------------------------------------------------------

SubType = Literal["user", "platform_admin"]
TokenUse = Literal["access", "refresh"]


def _create_token(
    *,
    subject_id: str,
    sub_type: SubType,
    token_use: TokenUse,
    expires_delta: timedelta,
    extra_claims: dict[str, Any] | None = None,
) -> str:
    now = datetime.now(timezone.utc)
    payload: dict[str, Any] = {
        "sub": subject_id,
        "sub_type": sub_type,
        "token_use": token_use,
        "iat": now,
        "exp": now + expires_delta,
        # Unique ID per token (standard JWT "jti" claim). Without this, two
        # tokens issued within the same second would be byte-for-byte
        # identical (every other claim matches), which breaks the UNIQUE
        # constraint on refresh_tokens.token_hash the moment that happens.
        "jti": secrets.token_urlsafe(16),
    }
    if extra_claims:
        payload.update(extra_claims)
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def create_access_token(*, subject_id: str, sub_type: SubType) -> str:
    return _create_token(
        subject_id=subject_id,
        sub_type=sub_type,
        token_use="access",
        expires_delta=timedelta(minutes=settings.access_token_expire_minutes),
    )


def create_refresh_token(*, subject_id: str, sub_type: SubType) -> str:
    return _create_token(
        subject_id=subject_id,
        sub_type=sub_type,
        token_use="refresh",
        expires_delta=timedelta(days=settings.refresh_token_expire_days),
    )


class InvalidTokenError(Exception):
    """Raised for any JWT problem: expired, bad signature, wrong token_use, malformed."""

    pass


def decode_token(token: str, *, expected_use: TokenUse) -> dict[str, Any]:
    """Verifies signature + expiry, then checks token_use matches what the
    caller expects. Raises InvalidTokenError on any problem — callers (the
    FastAPI dependencies in Step 3) catch this and turn it into a 401."""
    try:
        payload = jwt.decode(
            token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm]
        )
    except JWTError as exc:
        raise InvalidTokenError(str(exc)) from exc

    if payload.get("token_use") != expected_use:
        raise InvalidTokenError(
            f"expected token_use={expected_use!r}, got {payload.get('token_use')!r}"
        )
    return payload