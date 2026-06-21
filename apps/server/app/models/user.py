"""
A User is a person who can log in. Users are NOT scoped to one organization
directly — that relationship lives in OrganizationMember below, because one
person (e.g. a freelance support engineer) might belong to several orgs.

password_hash is nullable because later you might add SSO-only accounts
that never have a password at all.
"""

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.mixins import TimestampMixin


class User(Base, TimestampMixin):
    __tablename__ = "users"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # Required before login works, per our Part C decision — set True once
    # the user clicks the link sent to their email.
    is_email_verified: Mapped[bool] = mapped_column(Boolean, nullable=False, default=False)

    def __repr__(self) -> str:
        return f"<User id={self.id} email={self.email}>"