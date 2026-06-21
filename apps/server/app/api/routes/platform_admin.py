"""
Platform admin auth. Deliberately a SEPARATE router from app/api/routes/auth.py
(regular user auth) — same reasoning as the separate platform_admins DB
table and separate sub_type JWT claim: this is a different trust boundary
and should never share a code path with customer-facing auth.

NOTE: there is intentionally NO signup endpoint here. Platform admin
accounts are created directly in the database (or later, via an internal
CLI script) — never through a public HTTP endpoint. If you need to create
one locally, use `make shell-server` and a short Python snippet, e.g.:

    from app.core.security import hash_password
    # then INSERT INTO platform_admins ... with that hash

We'll likely add a proper CLI command for this in Part E.

KNOWN LIMITATION: login/refresh/logout here share the SAME cookie names
(access_token/refresh_token) as regular user auth, defined once in
app/core/cookies.py. If a single browser is somehow logged in as both a
regular user AND a platform admin at once, whichever logged in most
recently overwrites the other's cookie. Acceptable for an internal tool
with a small trusted team; worth revisiting (e.g. cookie name prefixing)
before platform-admin usage scales up.
"""

from app.api.deps.auth import get_current_platform_admin
from app.schemas.auth import CurrentPlatformAdminResponse
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import get_settings
from app.core.cookies import (
    REFRESH_TOKEN_COOKIE_NAME,
    clear_auth_cookies,
    set_auth_cookies,
)
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_raw_token,
    verify_password,
)
from app.db.database import get_db
from app.models import PlatformAdmin, RefreshToken
from app.schemas.auth import MessageResponse, PlatformAdminLoginRequest, PlatformAdminLoginResponse

router = APIRouter(prefix="/platform-admin", tags=["platform-admin"])
settings = get_settings()


@router.post("/login", response_model=PlatformAdminLoginResponse)
async def platform_admin_login(
    payload: PlatformAdminLoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> PlatformAdminLoginResponse:
    admin = await db.scalar(
        select(PlatformAdmin).where(PlatformAdmin.email == payload.email)
    )

    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
    )

    if admin is None:
        raise invalid_credentials

    if not verify_password(payload.password, admin.password_hash):
        raise invalid_credentials

    if not admin.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="This admin account has been deactivated",
        )

    # sub_type="platform_admin" here is what makes get_current_platform_admin
    # (Step 3) accept this token, and what makes get_current_user (regular
    # users) REJECT it — same token shape, completely different trust level,
    # enforced entirely by this one claim.
    access_token = create_access_token(subject_id=str(admin.id), sub_type="platform_admin")
    raw_refresh_token = create_refresh_token(subject_id=str(admin.id), sub_type="platform_admin")

    # Same pattern as regular user login — persist the HASH so this
    # session can be revoked later. RefreshToken.platform_admin_id is
    # exactly what Part B's CHECK constraint exists for: a row belongs to
    # EITHER a user OR a platform admin, never both.
    refresh_token_row = RefreshToken(
        platform_admin_id=admin.id,
        token_hash=hash_raw_token(raw_refresh_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.refresh_token_expire_days),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    db.add(refresh_token_row)
    await db.commit()

    set_auth_cookies(response, access_token=access_token, refresh_token=raw_refresh_token)

    return PlatformAdminLoginResponse(admin_id=admin.id, email=admin.email, name=admin.name)


@router.post("/refresh", response_model=MessageResponse)
async def platform_admin_refresh(
    response: Response,
    request: Request,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    """Mirrors /auth/refresh exactly, but scoped to platform_admin_id
    instead of user_id throughout — see that route's comments for the
    full reasoning on rotation + theft detection."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired session, please log in again",
    )

    if refresh_token is None:
        raise unauthorized

    try:
        payload = decode_token(refresh_token, expected_use="refresh")
    except InvalidTokenError:
        raise unauthorized

    if payload.get("sub_type") != "platform_admin":
        raise unauthorized

    token_hash = hash_raw_token(refresh_token)
    token_row = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )

    if token_row is None:
        raise unauthorized

    if token_row.revoked_at is not None:
        # Theft signature, same as user auth — nuke every active session
        # for this platform admin, not just this one token.
        await db.execute(
            RefreshToken.__table__.update()
            .where(
                RefreshToken.platform_admin_id == token_row.platform_admin_id,
                RefreshToken.revoked_at.is_(None),
            )
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await db.commit()
        raise unauthorized

    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise unauthorized

    admin = await db.scalar(
        select(PlatformAdmin).where(PlatformAdmin.id == token_row.platform_admin_id)
    )
    if admin is None or not admin.is_active:
        raise unauthorized

    new_access_token = create_access_token(subject_id=str(admin.id), sub_type="platform_admin")
    new_raw_refresh_token = create_refresh_token(
        subject_id=str(admin.id), sub_type="platform_admin"
    )

    token_row.revoked_at = datetime.now(timezone.utc)

    new_token_row = RefreshToken(
        platform_admin_id=admin.id,
        token_hash=hash_raw_token(new_raw_refresh_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    db.add(new_token_row)
    await db.commit()

    set_auth_cookies(
        response, access_token=new_access_token, refresh_token=new_raw_refresh_token
    )

    return MessageResponse(message="Session refreshed")


@router.post("/logout", response_model=MessageResponse)
async def platform_admin_logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    if refresh_token is not None:
        try:
            decode_token(refresh_token, expected_use="refresh")
            token_hash = hash_raw_token(refresh_token)
            token_row = await db.scalar(
                select(RefreshToken).where(RefreshToken.token_hash == token_hash)
            )
            if token_row is not None and token_row.revoked_at is None:
                token_row.revoked_at = datetime.now(timezone.utc)
                await db.commit()
        except InvalidTokenError:
            pass

    clear_auth_cookies(response)

    return MessageResponse(message="Logged out successfully")


@router.get("/me", response_model=CurrentPlatformAdminResponse)
async def platform_admin_whoami(
    current_admin: PlatformAdmin = Depends(get_current_platform_admin),
) -> CurrentPlatformAdminResponse:
    """Mirrors /auth/me, but relies entirely on get_current_platform_admin
    (the separate trust boundary dependency) — a regular user's session,
    no matter how valid, can never satisfy this, both because it reads a
    different cookie (admin_access_token) and because of the sub_type
    check inside that dependency."""
 
    return CurrentPlatformAdminResponse(
        admin_id=current_admin.id,
        email=current_admin.email,
        name=current_admin.name,
        is_active=current_admin.is_active,
    )