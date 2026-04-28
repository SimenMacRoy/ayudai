"""Audit log helper."""
from typing import Any
from uuid import UUID

from sqlalchemy.orm import Session

from app.models.audit_log import AuditLog


def record(
    db: Session,
    *,
    organization_id: UUID,
    actor_id: UUID | None,
    action: str,
    target: str = "",
    meta: dict[str, Any] | None = None,
) -> None:
    db.add(
        AuditLog(
            organization_id=organization_id,
            actor_id=actor_id,
            action=action,
            target=target,
            meta=meta or {},
        )
    )
    db.commit()
