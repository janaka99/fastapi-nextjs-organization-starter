"""
Platform admins are YOUR team — people who manage the whole platform across
every customer organization (support/billing/ops access). This is
deliberately a SEPARATE table from `users`, not a flag on it.

Why separate: org-level permission bugs (e.g. a bad role check) should
never be able to accidentally grant platform-wide access. Keeping platform
admin as its own table/login surface/JWT claim means the two trust
boundaries can never blur together by accident.

A platform admin may also happen to have a regular `users` row (e.g. they
also use the product), but that's tracked via linked_user_id only for
convenience — it grants no platform privileges by itself.
"""

import uuid

from sqlalchemy import Boolean, String
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from app.db.database import Base
from app.models.mixins import TimestampMixin


class PlatformAdmin(Base, TimestampMixin):
    __tablename__ = "platform_admins"

    id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), primary_key=True, default=uuid.uuid4
    )
    email: Mapped[str] = mapped_column(String(255), nullable=False, unique=True)
    name: Mapped[str | None] = mapped_column(String(255), nullable=True)
    password_hash: Mapped[str] = mapped_column(String(255), nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, nullable=False, default=True)

    def __repr__(self) -> str:
        return f"<PlatformAdmin id={self.id} email={self.email}>"