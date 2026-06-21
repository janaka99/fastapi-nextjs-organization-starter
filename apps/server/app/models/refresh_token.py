"""
Backs the httpOnly-cookie refresh token strategy from Part C.

We NEVER store the raw refresh token — only a hash of it (same idea as
password hashing). When a refresh request comes in, we hash the token from
the cookie and look up this row by that hash.

revoked_at lets us support "log out everywhere" (revoke all rows for a
user) and basic theft detection (if a revoked token is presented again,
that's a strong signal it was stolen — Part C will handle that case).

user_id and platform_admin_id are both nullable because a single token
belongs to EITHER a regular user OR a platform admin, never both — enforced
by the check constraint below.
"""

import uuid
from datetime import datetime

from sqlalchemy import CheckConstraint, DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.mixins import TimestampMixin


class RefreshToken(Base, TimestampMixin):
    __tablename__ = "refresh_tokens"
    __table_args__ = (
        CheckConstraint(
            "(user_id IS NOT NULL AND platform_admin_id IS NULL) OR "
            "(user_id IS NULL AND platform_admin_id IS NOT NULL)",
            name="ck_refresh_token_single_owner",
        ),
    )

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="CASCADE"), nullable=True
    )
    platform_admin_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("platform_admins.id", ondelete="CASCADE"), nullable=True
    )

    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    revoked_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    # Light forensics — helps a user recognize "oh that's my phone" in a
    # future "active sessions" UI, and helps you investigate token theft.
    user_agent: Mapped[str | None] = mapped_column(String(512), nullable=True)
    ip_address: Mapped[str | None] = mapped_column(String(64), nullable=True)

    def __repr__(self) -> str:
        return f"<RefreshToken id={self.id} user_id={self.user_id}>"