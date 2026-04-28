from datetime import datetime
from typing import Any
from uuid import UUID

from pydantic import BaseModel, ConfigDict


class DatasetOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    original_filename: str
    content_type: str
    size_bytes: int
    row_count: int
    column_count: int
    schema_json: dict[str, Any]
    created_at: datetime
