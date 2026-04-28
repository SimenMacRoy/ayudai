"""Alerts CRUD API."""
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import TenantContext, get_current_context
from app.db.session import get_db
from app.models.alert_rule import AlertRule
from app.repositories.repos import AlertRuleRepo, DatasetRepo
from app.schemas.alert_rule import AlertRuleCreate, AlertRuleOut, AlertRuleUpdate
from app.services import audit_service

router = APIRouter(prefix="/alerts", tags=["alerts"])


@router.get("", response_model=list[AlertRuleOut])
def list_alerts(
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> list[AlertRuleOut]:
    return [AlertRuleOut.model_validate(r) for r in AlertRuleRepo(db).list_for_org(ctx.organization.id)]


@router.post("", response_model=AlertRuleOut, status_code=status.HTTP_201_CREATED)
def create_alert(
    payload: AlertRuleCreate,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> AlertRuleOut:
    ds = DatasetRepo(db).get_for_org(payload.dataset_id, ctx.organization.id)
    if not ds:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "dataset_not_found")

    rule = AlertRule(
        organization_id=ctx.organization.id,
        dataset_id=payload.dataset_id,
        name=payload.name,
        column=payload.column,
        metric=payload.metric,
        operator=payload.operator,
        threshold=payload.threshold,
        recipients=[str(e) for e in payload.recipients],
        active=payload.active,
    )
    AlertRuleRepo(db).add(rule)
    db.commit()
    db.refresh(rule)
    audit_service.record(
        db, organization_id=ctx.organization.id, actor_id=ctx.user.id,
        action="alert.create", target=str(rule.id),
    )
    return AlertRuleOut.model_validate(rule)


@router.patch("/{rule_id}", response_model=AlertRuleOut)
def update_alert(
    rule_id: UUID,
    payload: AlertRuleUpdate,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> AlertRuleOut:
    rule = AlertRuleRepo(db).get_for_org(rule_id, ctx.organization.id)
    if not rule:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "alert_not_found")

    data = payload.model_dump(exclude_unset=True)
    if "recipients" in data and data["recipients"] is not None:
        data["recipients"] = [str(e) for e in data["recipients"]]
    for k, v in data.items():
        setattr(rule, k, v)
    db.commit()
    db.refresh(rule)
    return AlertRuleOut.model_validate(rule)


@router.delete("/{rule_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete_alert(
    rule_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> None:
    rule = AlertRuleRepo(db).get_for_org(rule_id, ctx.organization.id)
    if not rule:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "alert_not_found")
    AlertRuleRepo(db).delete(rule)
    db.commit()
    audit_service.record(
        db, organization_id=ctx.organization.id, actor_id=ctx.user.id,
        action="alert.delete", target=str(rule_id),
    )
