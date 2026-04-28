"""SMTP email delivery (used by scheduled report worker)."""
from __future__ import annotations

import smtplib
from email.message import EmailMessage
from pathlib import Path

from app.core.config import settings
from app.core.logging import get_logger

log = get_logger(__name__)


def send_report_email(
    *, recipients: list[str], subject: str, body: str, pdf_path: str | None = None
) -> None:
    if not settings.SMTP_HOST:
        log.warning("smtp_not_configured", recipients=recipients)
        return

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    if pdf_path:
        p = Path(pdf_path)
        if p.exists():
            msg.add_attachment(
                p.read_bytes(),
                maintype="application",
                subtype="pdf",
                filename=p.name,
            )

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as s:
        if settings.SMTP_TLS:
            s.starttls()
        if settings.SMTP_USER:
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        s.send_message(msg)
    log.info("email_sent", recipients=recipients, subject=subject)


def send_alert_email(
    *,
    recipients: list[str],
    rule_name: str,
    column: str,
    metric: str,
    operator_human: str,
    threshold: float,
    value: float,
    report_title: str,
    report_id: str,
) -> None:
    """Short, focused alert e-mail (no PDF attachment — alerts are about urgency)."""
    if not settings.SMTP_HOST:
        log.info(
            "smtp_not_configured_alert_skipped",
            recipients=recipients,
            rule=rule_name,
            value=value,
            threshold=threshold,
        )
        return

    subject = f"[AyudAI · Alerte] {rule_name}"
    body = (
        f"Bonjour,\n\n"
        f"Une alerte AyudAI a été déclenchée.\n\n"
        f"  Règle      : {rule_name}\n"
        f"  Colonne    : {column}\n"
        f"  Métrique   : {metric}\n"
        f"  Condition  : {operator_human} {threshold}\n"
        f"  Valeur     : {value}\n\n"
        f"Rapport associé : {report_title}\n"
        f"  → {report_id}\n\n"
        f"— AyudAI"
    )

    msg = EmailMessage()
    msg["From"] = settings.SMTP_FROM
    msg["To"] = ", ".join(recipients)
    msg["Subject"] = subject
    msg.set_content(body)

    with smtplib.SMTP(settings.SMTP_HOST, settings.SMTP_PORT) as s:
        if settings.SMTP_TLS:
            s.starttls()
        if settings.SMTP_USER:
            s.login(settings.SMTP_USER, settings.SMTP_PASSWORD)
        s.send_message(msg)
    log.info("alert_email_sent", recipients=recipients, rule=rule_name, value=value)
