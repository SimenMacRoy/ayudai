from pathlib import Path
from uuid import UUID

from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.responses import FileResponse
from sqlalchemy.orm import Session

from app.api.deps import TenantContext, get_current_context
from app.db.session import get_db
from app.repositories.repos import ReportRepo
from app.schemas.report import ReportCreateRequest, ReportListItem, ReportOut
from app.services import audit_service
from app.services.insight_profiles import list_profiles
from app.services.report_service import ReportService
from app.workers.dispatcher import dispatch_generate_report
router = APIRouter(prefix="/reports", tags=["reports"])


@router.get("/profiles")
def get_profiles() -> list[dict]:
    """Public to authenticated users: list available business profiles."""
    return list_profiles()


@router.post("", response_model=ReportOut, status_code=status.HTTP_202_ACCEPTED)
def create_report(
    payload: ReportCreateRequest,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> ReportOut:
    try:
        report = ReportService(db).create_pending(
            organization_id=ctx.organization.id,
            dataset_id=payload.dataset_id,
            title=payload.title,
            profile=payload.profile,
        )
    except ValueError as e:
        raise HTTPException(status.HTTP_404_NOT_FOUND, str(e)) from e

    # Dispatch async generation (Celery in prod, background thread in dev)
    dispatch_generate_report(report.id)

    audit_service.record(
        db,
        organization_id=ctx.organization.id,
        actor_id=ctx.user.id,
        action="report.create",
        target=str(report.id),
    )
    return ReportOut.model_validate(report)


@router.get("", response_model=list[ReportListItem])
def list_reports(
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> list[ReportListItem]:
    items = ReportRepo(db).list_for_org(ctx.organization.id)
    return [ReportListItem.model_validate(i) for i in items]


@router.get("/{report_id}", response_model=ReportOut)
def get_report(
    report_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> ReportOut:
    r = ReportRepo(db).get_for_org(report_id, ctx.organization.id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report_not_found")
    return ReportOut.model_validate(r)


@router.get("/{report_id}/pdf")
def download_report_pdf(
    report_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
):
    r = ReportRepo(db).get_for_org(report_id, ctx.organization.id)
    if not r or not r.pdf_path:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "pdf_not_available")
    p = Path(r.pdf_path)
    if not p.exists():
        raise HTTPException(status.HTTP_404_NOT_FOUND, "pdf_missing_on_disk")
    return FileResponse(str(p), media_type="application/pdf", filename=f"{r.title}.pdf")


# ---------- Phase 3 · Demande à ton rapport ---------------------------------

from app.models.report_question import ReportQuestion  # noqa: E402
from app.repositories.repos import ReportQuestionRepo  # noqa: E402
from app.schemas.report_question import AskRequest, ReportQuestionOut  # noqa: E402
from app.services.qa_service import answer_question  # noqa: E402


@router.post("/{report_id}/ask", response_model=ReportQuestionOut)
def ask_report(
    report_id: UUID,
    payload: AskRequest,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> ReportQuestionOut:
    r = ReportRepo(db).get_for_org(report_id, ctx.organization.id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report_not_found")
    if r.status != "completed":
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "report_not_ready")

    result = answer_question(r, payload.question)

    q = ReportQuestion(
        organization_id=ctx.organization.id,
        report_id=r.id,
        question=payload.question,
        answer=result["answer"],
        evidence_json=result["evidence"],
        source=result["source"],
    )
    ReportQuestionRepo(db).add(q)
    db.commit()
    db.refresh(q)
    audit_service.record(
        db, organization_id=ctx.organization.id, actor_id=ctx.user.id,
        action="report.ask", target=str(r.id),
    )
    return ReportQuestionOut.model_validate(q)


@router.get("/{report_id}/questions", response_model=list[ReportQuestionOut])
def list_report_questions(
    report_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> list[ReportQuestionOut]:
    r = ReportRepo(db).get_for_org(report_id, ctx.organization.id)
    if not r:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "report_not_found")
    items = ReportQuestionRepo(db).list_for_report(r.id, ctx.organization.id)
    return [ReportQuestionOut.model_validate(x) for x in items]
