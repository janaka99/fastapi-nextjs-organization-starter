"""
Import every model here. This file's only job is to make sure all models
are registered on Base.metadata before Alembic's autogenerate runs — if a
model is never imported anywhere, Alembic won't know it exists and will
silently skip it when generating a migration.
"""

from app.models.email_verification import EmailVerification
from app.models.invitation import Invitation
from app.models.organization import Organization
from app.models.organization_member import OrganizationMember
from app.models.platform_admin import PlatformAdmin
from app.models.refresh_token import RefreshToken
from app.models.user import User

__all__ = [
    "Organization",
    "User",
    "OrganizationMember",
    "PlatformAdmin",
    "RefreshToken",
    "EmailVerification",
    "Invitation",
]