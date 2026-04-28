from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field

from app.models.report import ReportStatus


class ReportCreateRequest(BaseModel):
    dataset_id: UUID
    title: str = Field(min_length=1, max_length=200)
    profile: str = Field(default="auto", max_length=20)


class ReportOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    dataset_id: UUID
    title: str
    profile: str
    status: ReportStatus
    metrics_json: dict[str, Any]
    ai_summary_json: dict[str, Any]
    pdf_path: str | None
    error_message: str | None
    created_at: datetime
    updated_at: datetime


class ReportListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    title: str
    profile: str
    status: ReportStatus
    created_at: datetime
