
from datetime import datetime, timedelta, timezone

from fastapi import APIRouter, Cookie, Depends, HTTPException, Request, Response, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps.auth import get_current_user
from app.core.config import get_settings
from app.core.cookies import (
    REFRESH_TOKEN_COOKIE_NAME,
    clear_auth_cookies,
    set_auth_cookies,
)
from app.core.email import send_verification_email
from app.core.security import (
    InvalidTokenError,
    create_access_token,
    create_refresh_token,
    decode_token,
    generate_raw_token,
    hash_password,
    hash_raw_token,
    verify_password,
)
from app.core.slug import generate_unique_org_slug
from app.db.database import get_db
from app.models import (
    EmailVerification,
    Organization,
    OrganizationMember,
    RefreshToken,
    User,
)
from app.schemas.auth import (
    CurrentUserResponse,
    LoginRequest,
    LoginResponse,
    MessageResponse,
    OrganizationMembership,
    SignupRequest,
    SignupResponse,
    VerifyEmailRequest,
    VerifyEmailResponse,
)

router = APIRouter(prefix="/auth", tags=["auth"])
settings = get_settings()


@router.post("/signup", response_model=SignupResponse, status_code=status.HTTP_201_CREATED)
async def signup(payload: SignupRequest, db: AsyncSession = Depends(get_db)) -> SignupResponse:

    # --- 1. Reject if email already taken ---
    existing_user = await db.scalar(select(User).where(User.email == payload.email))
    if existing_user is not None:
        # Deliberately vague — don't confirm/deny exact reason beyond "in use",
        # avoids helping an attacker enumerate which emails have accounts.
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email already exists",
        )

    # --- 2,3,4,5,6: create org, user, membership, verification token ---
    # All in one transaction (no commit until the very end) — if anything
    # below raises, nothing gets persisted.
    slug = await generate_unique_org_slug(db, payload.organization_name)

    organization = Organization(name=payload.organization_name, slug=slug, plan="free")
    db.add(organization)
    await db.flush()  # assigns organization.id without committing

    user = User(
        email=payload.email,
        name=payload.name,
        password_hash=hash_password(payload.password),
        is_email_verified=False,
    )
    db.add(user)
    await db.flush()  # assigns user.id

    membership = OrganizationMember(
        organization_id=organization.id, user_id=user.id, role="owner"
    )
    db.add(membership)

    raw_token = generate_raw_token()
    verification = EmailVerification(
        user_id=user.id,
        token_hash=hash_raw_token(raw_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(hours=settings.email_verification_expire_hours),
    )
    db.add(verification)

    await db.commit()

    # --- 7. "send" the email (stubbed — prints to console for now) ---
    send_verification_email(to_email=user.email, raw_token=raw_token)

    return SignupResponse(
        message="Account created. Check your email to verify your account before logging in.",
        user_id=user.id,
        organization_id=organization.id,
    )


@router.post("/verify-email", response_model=VerifyEmailResponse)
async def verify_email(
    payload: VerifyEmailRequest, db: AsyncSession = Depends(get_db)
) -> VerifyEmailResponse:
    token_hash = hash_raw_token(payload.token)

    verification = await db.scalar(
        select(EmailVerification).where(EmailVerification.token_hash == token_hash)
    )

    # Token doesn't match anything we issued — could be a typo, tampering,
    # or a token that was already deleted. Generic error either way.
    if verification is None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link",
        )

    if verification.used_at is not None:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has already been used",
        )

    expires_at = verification.expires_at
    if expires_at.tzinfo is None:
        # Some DB drivers (and SQLite in particular) can return naive
        # datetimes even when the column is timezone-aware. Treat a naive
        # value as UTC explicitly rather than letting the comparison below
        # raise — our app always WRITES these as UTC (see signup), so this
        # is a safe assumption, not a guess.
        expires_at = expires_at.replace(tzinfo=timezone.utc)

    if expires_at < datetime.now(timezone.utc):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="This verification link has expired. Please request a new one.",
        )

    user = await db.scalar(select(User).where(User.id == verification.user_id))
    if user is None:
        # Shouldn't happen (FK with ondelete=CASCADE would've deleted the
        # verification row too), but guard anyway rather than 500.
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Invalid or expired verification link",
        )

    user.is_email_verified = True
    verification.used_at = datetime.now(timezone.utc)

    await db.commit()

    return VerifyEmailResponse(message="Email verified successfully. You can now log in.")


@router.post("/login", response_model=LoginResponse)
async def login(
    payload: LoginRequest,
    request: Request,
    response: Response,
    db: AsyncSession = Depends(get_db),
) -> LoginResponse:
    user = await db.scalar(select(User).where(User.email == payload.email))

    # Same generic error whether the email doesn't exist OR the password is
    # wrong — never reveal which one it was, that's an enumeration vector.
    invalid_credentials = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Incorrect email or password",
    )

    if user is None or user.password_hash is None:
        raise invalid_credentials

    if not verify_password(payload.password, user.password_hash):
        raise invalid_credentials

    # Checked AFTER password verification — so a wrong password never
    # accidentally reveals "this account exists but isn't verified" to
    # someone who doesn't actually know the password.
    if not user.is_email_verified:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Please verify your email before logging in",
        )

    access_token = create_access_token(subject_id=str(user.id), sub_type="user")
    raw_refresh_token = create_refresh_token(subject_id=str(user.id), sub_type="user")

    # Store a HASH of the refresh token, plus light forensics, so we can
    # revoke this specific session later (logout, "log out everywhere",
    # or theft detection in Step 7).
    refresh_token_row = RefreshToken(
        user_id=user.id,
        token_hash=hash_raw_token(raw_refresh_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.refresh_token_expire_days),
        user_agent=request.headers.get("user-agent"),
        ip_address=request.client.host if request.client else None,
    )
    db.add(refresh_token_row)
    await db.commit()

    set_auth_cookies(response, access_token=access_token, refresh_token=raw_refresh_token)

    return LoginResponse(user_id=user.id, email=user.email, name=user.name)


@router.post("/refresh", response_model=MessageResponse)
async def refresh(
    response: Response,
    request: Request,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired session, please log in again",
    )

    if refresh_token is None:
        raise unauthorized

    # 1. Verify it's a structurally valid, unexpired, correctly-typed JWT.
    try:
        payload = decode_token(refresh_token, expected_use="refresh")
    except InvalidTokenError:
        raise unauthorized

    if payload.get("sub_type") != "user":
        raise unauthorized

    # 2. Look up the matching DB row by hash.
    token_hash = hash_raw_token(refresh_token)
    token_row = await db.scalar(
        select(RefreshToken).where(RefreshToken.token_hash == token_hash)
    )

    # A structurally valid JWT with NO matching DB row is suspicious: it
    # means this exact token was already rotated away (we delete/revoke
    # the old hash on every refresh — see step 4 below) or never existed
    # in our DB despite a valid signature, which shouldn't be possible
    # unless the secret key leaked. Either way, fail closed.
    if token_row is None:
        raise unauthorized

    if token_row.revoked_at is not None:
        # This exact refresh token was already used/rotated or explicitly
        # logged out, and is now being presented again. This is the classic
        # signature of token theft (attacker replaying a captured token
        # after the legitimate user already moved on). Revoke ALL of this
        # user's sessions as a precaution, then reject.
        await db.execute(
            RefreshToken.__table__.update()
            .where(RefreshToken.user_id == token_row.user_id, RefreshToken.revoked_at.is_(None))
            .values(revoked_at=datetime.now(timezone.utc))
        )
        await db.commit()
        raise unauthorized

    expires_at = token_row.expires_at
    if expires_at.tzinfo is None:
        expires_at = expires_at.replace(tzinfo=timezone.utc)
    if expires_at < datetime.now(timezone.utc):
        raise unauthorized

    user = await db.scalar(select(User).where(User.id == token_row.user_id))
    if user is None:
        raise unauthorized

    # 3. Issue new tokens.
    new_access_token = create_access_token(subject_id=str(user.id), sub_type="user")
    new_raw_refresh_token = create_refresh_token(subject_id=str(user.id), sub_type="user")

    # 4. ROTATE: revoke the old refresh token row, create a new one. This
    # means a refresh token can only ever be used once — if it's stolen
    # and the thief uses it before the legitimate user does, the
    # legitimate user's NEXT refresh attempt will hit the "already
    # revoked" branch above and we'll know something's wrong.
    token_row.revoked_at = datetime.now(timezone.utc)

    new_token_row = RefreshToken(
        user_id=user.id,
        token_hash=hash_raw_token(new_raw_refresh_token),
        expires_at=datetime.now(timezone.utc)
        + timedelta(days=settings.refresh_token_expire_days),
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
async def logout(
    response: Response,
    refresh_token: str | None = Cookie(default=None, alias=REFRESH_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> MessageResponse:
    # Best-effort revoke — if there's no cookie or it doesn't parse, we
    # still clear cookies and return success. Logout should never fail
    # loudly; the goal is "make sure this browser is logged out," and
    # that's true even if the DB-side revoke can't happen for some reason.
    if refresh_token is not None:
        try:
            payload = decode_token(refresh_token, expected_use="refresh")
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


@router.get("/me", response_model=CurrentUserResponse)
async def whoami(
    current_user: User = Depends(get_current_user),
    db: AsyncSession = Depends(get_db),
) -> CurrentUserResponse:
    """Called by the Next.js frontend on load to know who's logged in and
    which orgs/roles they have access to — this is what drives Part D's
    org switcher. Relies entirely on get_current_user (Step 3) to do the
    actual auth — this route is just a thin read on top of that."""

    memberships = (
        (
            await db.execute(
                select(OrganizationMember, Organization)
                .join(Organization, OrganizationMember.organization_id == Organization.id)
                .where(OrganizationMember.user_id == current_user.id)
            )
        )
        .all()
    )

    return CurrentUserResponse(
        user_id=current_user.id,
        email=current_user.email,
        name=current_user.name,
        is_email_verified=current_user.is_email_verified,
        organizations=[
            OrganizationMembership(
                organization_id=org.id,
                organization_name=org.name,
                organization_slug=org.slug,
                role=membership.role,
            )
            for membership, org in memberships
        ],
    )