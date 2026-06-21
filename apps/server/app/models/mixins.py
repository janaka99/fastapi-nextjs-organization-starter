"""
Shared mixin so every table gets created_at/updated_at without repeating
the column definitions everywhere. Inherit this ALONGSIDE Base, e.g.:

    class Organization(Base, TimestampMixin):
        ...
"""

from datetime import datetime

from sqlalchemy import DateTime, func
from sqlalchemy.orm import Mapped, mapped_column


class TimestampMixin:
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), server_default=func.now(), nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        onupdate=func.now(),
        nullable=False,
    )