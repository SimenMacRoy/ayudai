import enum
from typing import Any
from uuid import UUID

from sqlalchemy import Enum as SAEnum, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JSONBType, UUIDType
from app.models._mixins import TimestampMixin, UUIDPKMixin


class ReportStatus(str, enum.Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class Report(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "reports"

    organization_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    dataset_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    title: Mapped[str] = mapped_column(String(200), nullable=False)
    profile: Mapped[str] = mapped_column(String(20), nullable=False, default="auto")
    status: Mapped[ReportStatus] = mapped_column(
        SAEnum(ReportStatus, name="report_status", native_enum=False, length=20),
        default=ReportStatus.PENDING, nullable=False,
    )
    metrics_json: Mapped[dict[str, Any]] = mapped_column(JSONBType(), default=dict, nullable=False)
    ai_summary_json: Mapped[dict[str, Any]] = mapped_column(JSONBType(), default=dict, nullable=False)
    pdf_path: Mapped[str | None] = mapped_column(String(500), nullable=True)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)
