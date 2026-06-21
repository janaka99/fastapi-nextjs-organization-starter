"""
Centralizes how we set/clear auth cookies, so every login/refresh route
sets them with identical, correct flags — and so the two trust boundaries
(regular users vs platform admins) NEVER share a cookie name.

WHY SEPARATE COOKIE NAMES (not just separate paths):
A browser can hold two cookies with the SAME NAME but DIFFERENT PATHS at
once — e.g. "refresh_token" scoped to /auth and ALSO "refresh_token" scoped
to /platform-admin. That's not a clean overwrite, it's two coexisting
cookies, and any code that asks for "the" cookie by name without
specifying a path becomes ambiguous (this is a real bug we hit during
testing). Industry-standard fix used by real admin panels: fully distinct
cookie names per trust boundary, so there is no possible ambiguity, ever,
regardless of path scoping.

Cookie flag choices, and why:
  httponly=True   -> invisible to JavaScript entirely. This is the whole
                      point of the cookie strategy — kills token theft via
                      XSS, since there's no token for injected JS to read.
  secure=True     -> only sent over HTTPS. In local dev over plain HTTP
                      this would silently block the cookie from being set
                      at all, so we tie it to settings.ENVIRONMENT — only
                      "secure" in non-local environments.
  samesite="lax"  -> blocks the cookie being sent on most cross-site
                      requests (defense against CSRF) while still allowing
                      normal top-level navigation.
  path            -> each REFRESH cookie is scoped to its own router
                      prefix (/auth or /platform-admin) — never sent on
                      ordinary API calls. ACCESS cookies have no path
                      restriction since they're needed on every request,
                      but their distinct NAMES still keep the two trust
                      boundaries from colliding.
"""

from fastapi import Response

from app.core.config import get_settings

settings = get_settings()

# --- Regular user cookies ---
ACCESS_TOKEN_COOKIE_NAME = "access_token"
REFRESH_TOKEN_COOKIE_NAME = "refresh_token"
REFRESH_TOKEN_COOKIE_PATH = "/auth"  # covers /auth/refresh, /auth/logout, etc

# --- Platform admin cookies (fully separate names, not just separate paths) ---
ADMIN_ACCESS_TOKEN_COOKIE_NAME = "admin_access_token"
ADMIN_REFRESH_TOKEN_COOKIE_NAME = "admin_refresh_token"
ADMIN_REFRESH_TOKEN_COOKIE_PATH = "/platform-admin"

_IS_SECURE = settings.app_env != "local"


def _set_cookie_pair(
    response: Response,
    *,
    access_token: str,
    refresh_token: str,
    access_cookie_name: str,
    refresh_cookie_name: str,
    refresh_cookie_path: str,
) -> None:
    response.set_cookie(
        key=access_cookie_name,
        value=access_token,
        httponly=True,
        secure=_IS_SECURE,
        samesite="lax",
        max_age=settings.access_token_expire_minutes * 60,
        path="/",
    )
    response.set_cookie(
        key=refresh_cookie_name,
        value=refresh_token,
        httponly=True,
        secure=_IS_SECURE,
        samesite="lax",
        max_age=settings.refresh_token_expire_days * 24 * 60 * 60,
        path=refresh_cookie_path,
    )


def set_auth_cookies(response: Response, *, access_token: str, refresh_token: str) -> None:
    """Regular user session cookies."""
    _set_cookie_pair(
        response,
        access_token=access_token,
        refresh_token=refresh_token,
        access_cookie_name=ACCESS_TOKEN_COOKIE_NAME,
        refresh_cookie_name=REFRESH_TOKEN_COOKIE_NAME,
        refresh_cookie_path=REFRESH_TOKEN_COOKIE_PATH,
    )


def clear_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=ACCESS_TOKEN_COOKIE_NAME, path="/")
    response.delete_cookie(key=REFRESH_TOKEN_COOKIE_NAME, path=REFRESH_TOKEN_COOKIE_PATH)


def set_admin_auth_cookies(
    response: Response, *, access_token: str, refresh_token: str
) -> None:
    """Platform admin session cookies — completely separate names from
    set_auth_cookies above, so a browser can never end up with an
    ambiguous same-name cookie regardless of path scoping."""
    _set_cookie_pair(
        response,
        access_token=access_token,
        refresh_token=refresh_token,
        access_cookie_name=ADMIN_ACCESS_TOKEN_COOKIE_NAME,
        refresh_cookie_name=ADMIN_REFRESH_TOKEN_COOKIE_NAME,
        refresh_cookie_path=ADMIN_REFRESH_TOKEN_COOKIE_PATH,
    )


def clear_admin_auth_cookies(response: Response) -> None:
    response.delete_cookie(key=ADMIN_ACCESS_TOKEN_COOKIE_NAME, path="/")
    response.delete_cookie(
        key=ADMIN_REFRESH_TOKEN_COOKIE_NAME, path=ADMIN_REFRESH_TOKEN_COOKIE_PATH
    )