"""ReportQuestion — Phase 3: conversational Q&A grounded on a report.

Each question is persisted with its answer + structured evidence so the user
can revisit the conversation history and so we can audit what the co-pilot said.
"""
from uuid import UUID

from sqlalchemy import ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JSONBType, UUIDType
from app.models._mixins import TimestampMixin, UUIDPKMixin


class ReportQuestion(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "report_questions"

    organization_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    report_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("reports.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    question: Mapped[str] = mapped_column(String(500), nullable=False)
    answer: Mapped[str] = mapped_column(Text, nullable=False)
    # evidence: { intent, columns, values, source: "deterministic"|"ai" }
    evidence_json: Mapped[dict] = mapped_column(JSONBType(), nullable=False, default=dict)
    source: Mapped[str] = mapped_column(String(20), nullable=False, default="deterministic")
