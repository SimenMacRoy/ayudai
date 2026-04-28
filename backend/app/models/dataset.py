from typing import Any
from uuid import UUID

from sqlalchemy import BigInteger, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column

from app.db.base import Base
from app.db.types import JSONBType, UUIDType
from app.models._mixins import TimestampMixin, UUIDPKMixin


class Dataset(UUIDPKMixin, TimestampMixin, Base):
    __tablename__ = "datasets"

    organization_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("organizations.id", ondelete="CASCADE"),
        nullable=False, index=True,
    )
    uploader_id: Mapped[UUID] = mapped_column(
        UUIDType(as_uuid=True), ForeignKey("users.id", ondelete="SET NULL"), nullable=True
    )

    original_filename: Mapped[str] = mapped_column(String(255), nullable=False)
    storage_path: Mapped[str] = mapped_column(String(500), nullable=False)
    content_type: Mapped[str] = mapped_column(String(100), nullable=False)
    size_bytes: Mapped[int] = mapped_column(BigInteger, nullable=False)
    row_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)
    column_count: Mapped[int] = mapped_column(BigInteger, default=0, nullable=False)

    schema_json: Mapped[dict[str, Any]] = mapped_column(JSONBType(), default=dict, nullable=False)
