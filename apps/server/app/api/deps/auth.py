"""
The FastAPI dependencies every protected route uses. Three trust levels:

  get_current_user            -> "is this a logged-in user at all"
  require_org_role(*roles)    -> "is this user a member of THIS org with one
                                   of these roles" (factory — call it with
                                   the roles you want, e.g.
                                   require_org_role("owner", "admin"))
  get_current_platform_admin  -> "is this a logged-in platform admin"
                                  (completely separate trust boundary from
                                  the two above — see Part B's platform_admin
                                  model docstring for why)

All three read the ACCESS token from an httpOnly cookie (never from a
header/body) — this is the cookie-based strategy we committed to in Part C
planning. They never look at the refresh token; that's only ever read by
the dedicated /auth/refresh endpoint (Step 7).
"""

import uuid

from fastapi import Cookie, Depends, HTTPException, Path, status
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.cookies import ACCESS_TOKEN_COOKIE_NAME, ADMIN_ACCESS_TOKEN_COOKIE_NAME
from app.core.security import InvalidTokenError, decode_token
from app.db.database import get_db
from app.models import OrganizationMember, PlatformAdmin, User


async def get_current_user(
    access_token: str | None = Cookie(default=None, alias=ACCESS_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> User:
    """Verifies the access token cookie and loads the User row.

    Raises 401 if: no cookie present, token invalid/expired, token_use is
    wrong (e.g. someone passed a refresh token here), sub_type isn't
    "user", or the user_id in the token doesn't exist anymore (e.g. user
    was deleted after the token was issued)."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if access_token is None:
        raise unauthorized

    try:
        payload = decode_token(access_token, expected_use="access")
    except InvalidTokenError:
        raise unauthorized

    if payload.get("sub_type") != "user":
        raise unauthorized

    try:
        user_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        raise unauthorized

    user = await db.scalar(select(User).where(User.id == user_id))
    if user is None:
        raise unauthorized

    return user


def require_org_role(*allowed_roles: str):
    """Dependency FACTORY. Usage in a route:

        @router.get("/orgs/{organization_id}/agents")
        async def list_agents(
            organization_id: uuid.UUID,
            membership: OrganizationMember = Depends(require_org_role("owner", "admin", "member")),
        ):
            ...

    Reads organization_id from the URL path (must be named exactly that in
    your route signature), checks the current user has a membership row in
    that org with one of the allowed roles. Returns the membership row
    itself, in case the route wants to know the exact role.

    Raises 401 if not logged in at all, 403 if logged in but wrong
    org/role, 404 if the org doesn't exist (avoids leaking "org exists but
    you can't see it" vs "org doesn't exist" as different signals — both
    look the same to an unauthorized caller).
    """

    async def dependency(
        organization_id: uuid.UUID = Path(...),
        current_user: User = Depends(get_current_user),
        db: AsyncSession = Depends(get_db),
    ) -> OrganizationMember:
        membership = await db.scalar(
            select(OrganizationMember).where(
                OrganizationMember.organization_id == organization_id,
                OrganizationMember.user_id == current_user.id,
            )
        )

        if membership is None:
            # Same 404 whether the org doesn't exist or the user just isn't
            # a member of it — don't leak which case it is.
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND, detail="Organization not found"
            )

        if membership.role not in allowed_roles:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Requires one of roles: {', '.join(allowed_roles)}",
            )

        return membership

    return dependency


async def get_current_platform_admin(
    admin_access_token: str | None = Cookie(default=None, alias=ADMIN_ACCESS_TOKEN_COOKIE_NAME),
    db: AsyncSession = Depends(get_db),
) -> PlatformAdmin:
    """Separate trust boundary from get_current_user — reads its OWN
    cookie (admin_access_token, not access_token) so the two sessions can
    never collide in the same browser, and checks sub_type ==
    'platform_admin' as a second layer of defense even though the
    separate cookie name already makes confusion between the two
    structurally impossible."""

    unauthorized = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Not authenticated as platform admin",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if admin_access_token is None:
        raise unauthorized

    try:
        payload = decode_token(admin_access_token, expected_use="access")
    except InvalidTokenError:
        raise unauthorized

    if payload.get("sub_type") != "platform_admin":
        raise unauthorized

    try:
        admin_id = uuid.UUID(payload["sub"])
    except (KeyError, ValueError):
        raise unauthorized

    admin = await db.scalar(
        select(PlatformAdmin).where(
            PlatformAdmin.id == admin_id, PlatformAdmin.is_active == True  # noqa: E712
        )
    )
    if admin is None:
        raise unauthorized

    return admin