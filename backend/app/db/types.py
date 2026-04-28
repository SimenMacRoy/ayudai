"""Cross-DB type aliases.

In production we use PostgreSQL with native UUID/JSONB/ARRAY/ENUM.
In dev (SQLite, no Docker) we transparently fall back to portable types.
Switch is driven by DATABASE_URL.
"""
from __future__ import annotations

import json
import uuid

from sqlalchemy import CHAR, JSON, String, TypeDecorator
from sqlalchemy.dialects.postgresql import ARRAY as PG_ARRAY
from sqlalchemy.dialects.postgresql import ENUM as PG_ENUM
from sqlalchemy.dialects.postgresql import JSONB as PG_JSONB
from sqlalchemy.dialects.postgresql import UUID as PG_UUID

from app.core.config import settings

_USE_PG = settings.DATABASE_URL.startswith("postgres")


class _UUIDChar(TypeDecorator):
    impl = CHAR(36)
    cache_ok = True

    def process_bind_param(self, value, dialect):  # noqa: ARG002
        if value is None:
            return None
        return str(value)

    def process_result_value(self, value, dialect):  # noqa: ARG002
        if value is None:
            return None
        return uuid.UUID(value) if not isinstance(value, uuid.UUID) else value


class _JSONText(TypeDecorator):
    impl = JSON
    cache_ok = True

    def process_bind_param(self, value, dialect):  # noqa: ARG002
        return value

    def process_result_value(self, value, dialect):  # noqa: ARG002
        if isinstance(value, str):
            try:
                return json.loads(value)
            except Exception:  # noqa: BLE001
                return value
        return value


class _StringList(TypeDecorator):
    """SQLite-friendly list[str] stored as JSON."""
    impl = JSON
    cache_ok = True

    def process_bind_param(self, value, dialect):  # noqa: ARG002
        return list(value) if value is not None else []

    def process_result_value(self, value, dialect):  # noqa: ARG002
        if value is None:
            return []
        if isinstance(value, str):
            try:
                return json.loads(value)
            except Exception:  # noqa: BLE001
                return []
        return list(value)


def UUIDType(as_uuid: bool = True):  # noqa: N802
    return PG_UUID(as_uuid=as_uuid) if _USE_PG else _UUIDChar()


def JSONBType():  # noqa: N802
    return PG_JSONB if _USE_PG else _JSONText()


def StringArrayType(item_len: int = 254):  # noqa: N802
    return PG_ARRAY(String(item_len)) if _USE_PG else _StringList()


def EnumType(*values: str, name: str):  # noqa: N802
    if _USE_PG:
        return PG_ENUM(*values, name=name, create_type=True)
    return String(40)
