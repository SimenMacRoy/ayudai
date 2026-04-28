from datetime import datetime
from typing import Literal
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


Operator = Literal["gt", "gte", "lt", "lte", "delta_gt", "delta_lt", "delta_abs_gt"]
Metric = Literal["sum", "mean", "median", "min", "max", "row_count", "delta_pct"]


class AlertRuleCreate(BaseModel):
    dataset_id: UUID
    name: str = Field(min_length=1, max_length=150)
    column: str = Field(min_length=1, max_length=120)
    metric: Metric = "sum"
    operator: Operator
    threshold: float
    recipients: list[EmailStr] = Field(min_length=1, max_length=20)
    active: bool = True

    @field_validator("recipients", mode="before")
    @classmethod
    def _coerce(cls, v):  # noqa: ANN001
        if isinstance(v, list):
            return [str(x).strip() for x in v if str(x).strip()]
        return v


class AlertRuleUpdate(BaseModel):
    name: str | None = None
    threshold: float | None = None
    operator: Operator | None = None
    metric: Metric | None = None
    recipients: list[EmailStr] | None = None
    active: bool | None = None


class AlertRuleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    dataset_id: UUID
    name: str
    column: str
    metric: str
    operator: str
    threshold: float
    recipients: list[str]
    active: bool
    last_triggered_at: datetime | None
    created_at: datetime
