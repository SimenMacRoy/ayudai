from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import TenantContext, get_current_context
from app.db.session import get_db
from app.models.schedule import Schedule
from app.repositories.repos import DatasetRepo, ScheduleRepo
from app.schemas.schedule import ScheduleCreate, ScheduleOut, ScheduleUpdate
from app.services import audit_service

router = APIRouter(prefix="/schedules", tags=["schedules"])


@router.post("", response_model=ScheduleOut, status_code=status.HTTP_201_CREATED)
def create_schedule(
    payload: ScheduleCreate,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> ScheduleOut:
    if not DatasetRepo(db).get_for_org(payload.dataset_id, ctx.organization.id):
        raise HTTPException(status.HTTP_404_NOT_FOUND, "dataset_not_found")

    s = Schedule(
        organization_id=ctx.organization.id,
        dataset_id=payload.dataset_id,
        name=payload.name,
        cron=payload.cron,
        recipients=[str(r) for r in payload.recipients],
        active=payload.active,
    )
    ScheduleRepo(db).add(s)
    db.commit()
    db.refresh(s)
    audit_service.record(
        db, organization_id=ctx.organization.id, actor_id=ctx.user.id,
        action="schedule.create", target=str(s.id),
    )
    return ScheduleOut.model_validate(s)


@router.get("", response_model=list[ScheduleOut])
def list_schedules(
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> list[ScheduleOut]:
    return [ScheduleOut.model_validate(x) for x in ScheduleRepo(db).list_for_org(ctx.organization.id)]


@router.patch("/{schedule_id}", response_model=ScheduleOut)
def update_schedule(
    schedule_id: UUID,
    payload: ScheduleUpdate,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> ScheduleOut:
    repo = ScheduleRepo(db)
    s = repo.get_for_org(schedule_id, ctx.organization.id)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "schedule_not_found")
    if payload.name is not None:
        s.name = payload.name
    if payload.cron is not None:
        s.cron = payload.cron
    if payload.recipients is not None:
        s.recipients = [str(r) for r in payload.recipients]
    if payload.active is not None:
        s.active = payload.active
    db.commit()
    db.refresh(s)
    return ScheduleOut.model_validate(s)


@router.delete("/{schedule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_schedule(
    schedule_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> None:
    repo = ScheduleRepo(db)
    s = repo.get_for_org(schedule_id, ctx.organization.id)
    if not s:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "schedule_not_found")
    repo.delete(s)
    db.commit()
