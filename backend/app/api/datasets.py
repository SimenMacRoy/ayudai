from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import TenantContext, get_current_context
from app.db.session import get_db
from app.repositories.repos import DatasetRepo
from app.schemas.dataset import DatasetOut
from app.services import audit_service
from app.services.ingestion_service import IngestionError, IngestionService

router = APIRouter(prefix="/datasets", tags=["datasets"])


@router.post("", response_model=DatasetOut, status_code=status.HTTP_201_CREATED)
def upload_dataset(
    file: UploadFile = File(...),
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> DatasetOut:
    try:
        ds = IngestionService(db).ingest_upload(
            organization_id=ctx.organization.id,
            uploader_id=ctx.user.id,
            file=file,
        )
    except IngestionError as e:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(e)) from e

    audit_service.record(
        db,
        organization_id=ctx.organization.id,
        actor_id=ctx.user.id,
        action="dataset.upload",
        target=str(ds.id),
        meta={"filename": ds.original_filename, "rows": ds.row_count},
    )
    return DatasetOut.model_validate(ds)


@router.get("", response_model=list[DatasetOut])
def list_datasets(
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> list[DatasetOut]:
    items = DatasetRepo(db).list_for_org(ctx.organization.id)
    return [DatasetOut.model_validate(i) for i in items]


@router.get("/{dataset_id}", response_model=DatasetOut)
def get_dataset(
    dataset_id: UUID,
    ctx: TenantContext = Depends(get_current_context),
    db: Session = Depends(get_db),
) -> DatasetOut:
    ds = DatasetRepo(db).get_for_org(dataset_id, ctx.organization.id)
    if not ds:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "dataset_not_found")
    return DatasetOut.model_validate(ds)
