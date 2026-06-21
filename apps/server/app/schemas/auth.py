import uuid 
from datetime import datetime
from pydantic import BaseModel,EmailStr, Field, field_validator


# ----------
# Signup 
# ----------
 
 
class SignupRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    name: str | None = Field(default=None, max_length=255)
    organization_name: str = Field(min_length=1, max_length=255)
 
    @field_validator("password")
    @classmethod
    def password_has_letter_and_number(cls, v: str) -> str:
        # Basic strength rule — not trying to be exhaustive here, just
        # blocking the worst cases (e.g. "12345678" or "password").
        has_letter = any(c.isalpha() for c in v)
        has_digit = any(c.isdigit() for c in v)
        if not (has_letter and has_digit):
            raise ValueError("password must contain at least one letter and one number")
        return v
 
 
class SignupResponse(BaseModel):
    message: str
    user_id: uuid.UUID
    organization_id: uuid.UUID


# -----------------------
# Email verification
# -----------------------
 
 
class VerifyEmailRequest(BaseModel):
    token: str
 
class VerifyEmailResponse(BaseModel):
    message: str


# --------------
# Login
# --------------
 
 
class LoginRequest(BaseModel):
    email: EmailStr
    password: str
 
 
class LoginResponse(BaseModel):
    """Tokens themselves are NOT in this body — they're set as httpOnly
    cookies by the route handler. This response just confirms identity so
    the frontend can render the right UI without parsing the JWT itself."""
 
    user_id: uuid.UUID
    email: EmailStr
    name: str | None


# ---------------------------------------------------------------------------
# Current-user info (returned by a "whoami" style endpoint, and reused
# anywhere we need to describe the logged-in user)
# ---------------------------------------------------------------------------
 
 
class OrganizationMembership(BaseModel):
    organization_id: uuid.UUID
    organization_name: str
    organization_slug: str
    role: str
 
 
class CurrentUserResponse(BaseModel):
    user_id: uuid.UUID
    email: EmailStr
    name: str | None
    is_email_verified: bool
    organizations: list[OrganizationMembership]
 
 
# ---------------------------------------------------------------------------
# Platform admin login (separate, deliberately not sharing schemas with
# regular user login even though the shape looks similar right now —
# keeping them separate means we can evolve them independently without
# entangling the two trust boundaries)
# ---------------------------------------------------------------------------
 
 
class PlatformAdminLoginRequest(BaseModel):
    email: EmailStr
    password: str
 
 
class PlatformAdminLoginResponse(BaseModel):
    admin_id: uuid.UUID
    email: EmailStr
    name: str | None
 
class CurrentPlatformAdminResponse(BaseModel):
    """Returned by /platform-admin/me. Deliberately has NO organizations
    field — platform admins aren't members of any org; that's the entire
    point of the separate trust boundary. If you find yourself wanting to
    add org data here, stop and reconsider whether that belongs in a
    DIFFERENT platform-admin-only endpoint instead (e.g. "list all orgs"),
    not bolted onto identity info."""
 
    admin_id: uuid.UUID
    email: EmailStr
    name: str | None
    is_active: bool
 
# ---------------------------------------------------------------------------
# Generic message response (logout, password reset request, etc — anywhere
# we just need to confirm "done" without returning data)
# ---------------------------------------------------------------------------
 
 
class MessageResponse(BaseModel):
    message: str