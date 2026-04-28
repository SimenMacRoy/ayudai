from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import StringArrayType, UUIDType
from app.models._mixins import TimestampMixin, UUIDPKMixin


class Schedule(UUIDPKMixin, TimestampMixin, Base):
    """Recurring report-generation + email-delivery schedule."""
    __tablename__ = "schedules"

    organization_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    dataset_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"), nullable=False
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    cron: Mapped[str] = mapped_column(String(100), nullable=False)  # e.g. "0 8 * * MON"
    recipients: Mapped[list[str]] = mapped_column(StringArrayType(254), nullable=False, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)
