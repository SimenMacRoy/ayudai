"""Secure CSV/XLSX ingestion: validation, parsing, schema inference, persistence."""
from __future__ import annotations

import os
import re
from pathlib import Path
from uuid import UUID, uuid4

import pandas as pd
from fastapi import UploadFile
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.logging import get_logger
from app.models.dataset import Dataset
from app.repositories.repos import DatasetRepo

log = get_logger(__name__)

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls"}
ALLOWED_MIME = {
    "text/csv",
    "application/vnd.ms-excel",
    "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    "application/octet-stream",  # some browsers
}
SAFE_FILENAME = re.compile(r"[^A-Za-z0-9._-]+")


class IngestionError(Exception):
    pass


def _safe_name(name: str) -> str:
    base = os.path.basename(name)
    return SAFE_FILENAME.sub("_", base)[:200] or "upload"


def _validate(file: UploadFile, size_bytes: int) -> str:
    if size_bytes <= 0:
        raise IngestionError("empty_file")
    if size_bytes > settings.MAX_UPLOAD_MB * 1024 * 1024:
        raise IngestionError("file_too_large")

    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise IngestionError("unsupported_extension")

    if file.content_type and file.content_type not in ALLOWED_MIME:
        # be permissive but log; we re-validate by parsing below
        log.warning("unexpected_mime", content_type=file.content_type)
    return ext


def _read_dataframe(path: Path, ext: str) -> pd.DataFrame:
    try:
        if ext == ".csv":
            return pd.read_csv(path)
        return pd.read_excel(path)
    except Exception as e:  # noqa: BLE001
        raise IngestionError(f"parse_failed: {e.__class__.__name__}") from e


def _infer_schema(df: pd.DataFrame) -> dict:
    cols = []
    for c in df.columns:
        s = df[c]
        cols.append(
            {
                "name": str(c),
                "dtype": str(s.dtype),
                "non_null": int(s.notna().sum()),
                "nulls": int(s.isna().sum()),
                "unique": int(s.nunique(dropna=True)),
            }
        )
    return {"columns": cols}


class IngestionService:
    def __init__(self, db: Session):
        self.db = db
        self.repo = DatasetRepo(db)

    def ingest_upload(
        self,
        *,
        organization_id: UUID,
        uploader_id: UUID,
        file: UploadFile,
    ) -> Dataset:
        # Read into memory once (capped) to enforce size before disk write
        contents = file.file.read()
        size = len(contents)
        ext = _validate(file, size)

        org_dir = Path(settings.STORAGE_DIR) / str(organization_id)
        org_dir.mkdir(parents=True, exist_ok=True)
        dataset_id = uuid4()
        stored_name = f"{dataset_id}{ext}"
        path = org_dir / stored_name
        path.write_bytes(contents)

        try:
            df = _read_dataframe(path, ext)
        except IngestionError:
            path.unlink(missing_ok=True)
            raise

        schema = _infer_schema(df)
        ds = Dataset(
            id=dataset_id,
            organization_id=organization_id,
            uploader_id=uploader_id,
            original_filename=_safe_name(file.filename or "upload"),
            storage_path=str(path),
            content_type=file.content_type or "application/octet-stream",
            size_bytes=size,
            row_count=int(len(df)),
            column_count=int(len(df.columns)),
            schema_json=schema,
        )
        self.repo.add(ds)
        self.db.commit()
        self.db.refresh(ds)
        log.info("dataset_ingested", dataset_id=str(ds.id), rows=ds.row_count, cols=ds.column_count)
        return ds
