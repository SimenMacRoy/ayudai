"""HTML→PDF report rendering with WeasyPrint."""
from __future__ import annotations

from datetime import datetime
from pathlib import Path
from typing import Any
from uuid import UUID

from jinja2 import Environment, FileSystemLoader, select_autoescape

from app.core.config import settings

_TEMPLATES_DIR = Path(__file__).resolve().parent.parent / "templates"
_env = Environment(
    loader=FileSystemLoader(str(_TEMPLATES_DIR)),
    autoescape=select_autoescape(["html", "xml"]),
)


def render_report_html(
    *, title: str, dataset_name: str, metrics: dict[str, Any], summary: dict[str, Any]
) -> str:
    tpl = _env.get_template("report.html")
    return tpl.render(
        title=title,
        dataset_name=dataset_name,
        metrics=metrics,
        summary=summary,
        generated_at=datetime.utcnow().isoformat(timespec="seconds") + "Z",
    )


def render_pdf(
    *, organization_id: UUID, report_id: UUID, html: str
) -> str | None:
    """Render an HTML string to PDF. Returns path or None if WeasyPrint not installed."""
    try:
        # Local import: WeasyPrint is heavy and only needed in the worker / when available.
        from weasyprint import HTML  # type: ignore
    except Exception:  # noqa: BLE001
        # Dev-mode fallback: skip PDF entirely (e.g., no system libs on Windows).
        return None

    out_dir = Path(settings.STORAGE_DIR) / str(organization_id) / "reports"
    out_dir.mkdir(parents=True, exist_ok=True)
    out_path = out_dir / f"{report_id}.pdf"
    HTML(string=html).write_pdf(str(out_path))
    return str(out_path)
