from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict, Field


class AskRequest(BaseModel):
    question: str = Field(min_length=2, max_length=500)


class ReportQuestionOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    report_id: UUID
    question: str
    answer: str
    evidence_json: dict[str, Any]
    source: str
    created_at: datetime
