"""AlertRule — Phase 2b: proactive thresholds on numeric columns.

A rule fires when, for a generated report on the bound dataset, the chosen
metric of `column` crosses `threshold` according to `operator`.

Operators:
  gt   — value > threshold
  gte  — value >= threshold
  lt   — value < threshold
  lte  — value <= threshold
  delta_gt   — Δ% vs previous report > threshold
  delta_lt   — Δ% vs previous report < threshold
  delta_abs_gt — |Δ%| vs previous report > threshold

Metric:
  sum | mean | median | min | max | row_count | delta_pct
"""
from datetime import datetime
from uuid import UUID

from sqlalchemy import Boolean, DateTime, Float, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import StringArrayType, UUIDType
from app.models._mixins import TimestampMixin, UUIDPKMixin


class AlertRule(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "alert_rules"

    organization_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    dataset_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("datasets.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    name: Mapped[str] = mapped_column(String(150), nullable=False)
    column: Mapped[str] = mapped_column(String(120), nullable=False)
    metric: Mapped[str] = mapped_column(String(20), nullable=False, default="sum")
    operator: Mapped[str] = mapped_column(String(20), nullable=False)
    threshold: Mapped[float] = mapped_column(Float, nullable=False)
    recipients: Mapped[list[str]] = mapped_column(StringArrayType(254), nullable=False, default=list)
    active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)
    last_triggered_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True,
    )
