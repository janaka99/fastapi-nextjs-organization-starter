"""
An org admin/owner invites someone by email to join their org with a given
role. The invited person may or may not have a users row yet — that's
exactly why this is its own table rather than just an organization_members
row: the membership doesn't exist until the invite is accepted.

Flow:
  1. Admin invites jane@acme.com as 'member' -> row created here, status='pending'
  2. Email sent with a link containing the raw token (we store only the hash)
  3. Jane clicks link:
     - if she has no account yet -> she signs up, account auto-verified
       (the invite link itself proves email ownership), row's status -> 'accepted'
     - if she already has an account -> just adds an organization_members row
  4. invited_by_user_id lets you show "invited by Alex" in the UI
"""

import uuid
from datetime import datetime

from sqlalchemy import DateTime, ForeignKey, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.mixins import TimestampMixin


class Invitation(Base, TimestampMixin):
    __tablename__ = "invitations"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    organization_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"), nullable=False
    )
    invited_by_user_id: Mapped[uuid.UUID | None] = mapped_column(
        UUID(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    email: Mapped[str] = mapped_column(String(255), nullable=False)
    role: Mapped[str] = mapped_column(String(50), nullable=False, default="member")

    token_hash: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    status: Mapped[str] = mapped_column(String(50), nullable=False, default="pending")
    # status: 'pending' | 'accepted' | 'revoked' | 'expired'

    expires_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), nullable=False)
    accepted_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    def __repr__(self) -> str:
        return f"<Invitation id={self.id} email={self.email} org={self.organization_id}>"