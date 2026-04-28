from datetime import datetime
from uuid import UUID

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


def _validate_cron(v: str) -> str:
    parts = v.strip().split()
    if len(parts) != 5:
        raise ValueError("cron must have 5 fields (m h dom mon dow)")
    return v.strip()


class ScheduleCreate(BaseModel):
    dataset_id: UUID
    name: str = Field(min_length=1, max_length=150)
    cron: str
    recipients: list[EmailStr] = Field(min_length=1, max_length=20)
    active: bool = True

    @field_validator("cron")
    @classmethod
    def _cron(cls, v: str) -> str:
        return _validate_cron(v)


class ScheduleUpdate(BaseModel):
    name: str | None = Field(default=None, min_length=1, max_length=150)
    cron: str | None = None
    recipients: list[EmailStr] | None = None
    active: bool | None = None

    @field_validator("cron")
    @classmethod
    def _cron(cls, v: str | None) -> str | None:
        return _validate_cron(v) if v else v


class ScheduleOut(BaseModel):
    model_config = ConfigDict(from_attributes=True)
    id: UUID
    dataset_id: UUID
    name: str
    cron: str
    recipients: list[str]
    active: bool
    last_run_at: datetime | None
    next_run_at: datetime | None
    created_at: datetime
