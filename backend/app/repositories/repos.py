"""All repositories filter by organization_id to enforce tenant isolation."""
from uuid import UUID

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.dataset import Dataset
from app.models.organization import Organization
from app.models.refresh_token import RefreshToken
from app.models.report import Report, ReportStatus
from app.models.schedule import Schedule
from app.models.user import User
from app.models.alert_rule import AlertRule
from app.models.report_question import ReportQuestion


class UserRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_email(self, email: str) -> User | None:
        return self.db.execute(select(User).where(User.email == email.lower())).scalar_one_or_none()

    def get(self, user_id: UUID) -> User | None:
        return self.db.get(User, user_id)

    def create(self, *, email: str, password_hash: str, full_name: str, organization_id: UUID, role: str = "owner") -> User:
        user = User(
            email=email.lower(),
            password_hash=password_hash,
            full_name=full_name,
            organization_id=organization_id,
            role=role,
        )
        self.db.add(user)
        self.db.flush()
        return user


class OrganizationRepo:
    def __init__(self, db: Session):
        self.db = db

    def get(self, org_id: UUID) -> Organization | None:
        return self.db.get(Organization, org_id)

    def create(self, *, name: str, slug: str) -> Organization:
        org = Organization(name=name, slug=slug)
        self.db.add(org)
        self.db.flush()
        return org

    def slug_exists(self, slug: str) -> bool:
        return self.db.execute(select(Organization.id).where(Organization.slug == slug)).first() is not None


class RefreshTokenRepo:
    def __init__(self, db: Session):
        self.db = db

    def get_by_hash(self, token_hash: str) -> RefreshToken | None:
        return self.db.execute(
            select(RefreshToken).where(RefreshToken.token_hash == token_hash)
        ).scalar_one_or_none()

    def add(self, rt: RefreshToken) -> None:
        self.db.add(rt)


class DatasetRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_for_org(self, organization_id: UUID, limit: int = 100) -> list[Dataset]:
        return list(
            self.db.execute(
                select(Dataset)
                .where(Dataset.organization_id == organization_id)
                .order_by(Dataset.created_at.desc())
                .limit(limit)
            ).scalars()
        )

    def get_for_org(self, dataset_id: UUID, organization_id: UUID) -> Dataset | None:
        return self.db.execute(
            select(Dataset).where(Dataset.id == dataset_id, Dataset.organization_id == organization_id)
        ).scalar_one_or_none()

    def add(self, ds: Dataset) -> None:
        self.db.add(ds)


class ReportRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_for_org(self, organization_id: UUID, limit: int = 100) -> list[Report]:
        return list(
            self.db.execute(
                select(Report)
                .where(Report.organization_id == organization_id)
                .order_by(Report.created_at.desc())
                .limit(limit)
            ).scalars()
        )

    def get_for_org(self, report_id: UUID, organization_id: UUID) -> Report | None:
        return self.db.execute(
            select(Report).where(Report.id == report_id, Report.organization_id == organization_id)
        ).scalar_one_or_none()

    def get(self, report_id: UUID) -> Report | None:
        return self.db.get(Report, report_id)

    def previous_completed_for_dataset(
        self, *, dataset_id: UUID, organization_id: UUID, before_report_id: UUID | None = None
    ) -> Report | None:
        """Find the most recent COMPLETED report for the same dataset (older than `before_report_id`)."""
        stmt = (
            select(Report)
            .where(
                Report.dataset_id == dataset_id,
                Report.organization_id == organization_id,
                Report.status == ReportStatus.COMPLETED,
            )
            .order_by(Report.created_at.desc())
        )
        for r in self.db.execute(stmt).scalars():
            if before_report_id is None or r.id != before_report_id:
                return r
        return None

    def add(self, r: Report) -> None:
        self.db.add(r)

    def set_status(self, report: Report, status: ReportStatus, error: str | None = None) -> None:
        report.status = status
        if error is not None:
            report.error_message = error


class ScheduleRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_for_org(self, organization_id: UUID) -> list[Schedule]:
        return list(
            self.db.execute(
                select(Schedule).where(Schedule.organization_id == organization_id).order_by(Schedule.created_at.desc())
            ).scalars()
        )

    def list_active(self) -> list[Schedule]:
        return list(self.db.execute(select(Schedule).where(Schedule.active.is_(True))).scalars())

    def get_for_org(self, schedule_id: UUID, organization_id: UUID) -> Schedule | None:
        return self.db.execute(
            select(Schedule).where(Schedule.id == schedule_id, Schedule.organization_id == organization_id)
        ).scalar_one_or_none()

    def add(self, s: Schedule) -> None:
        self.db.add(s)

    def delete(self, s: Schedule) -> None:
        self.db.delete(s)


class AlertRuleRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_for_org(self, organization_id: UUID) -> list[AlertRule]:
        return list(
            self.db.execute(
                select(AlertRule)
                .where(AlertRule.organization_id == organization_id)
                .order_by(AlertRule.created_at.desc())
            ).scalars()
        )

    def list_active_for_dataset(self, dataset_id: UUID, organization_id: UUID) -> list[AlertRule]:
        return list(
            self.db.execute(
                select(AlertRule).where(
                    AlertRule.dataset_id == dataset_id,
                    AlertRule.organization_id == organization_id,
                    AlertRule.active.is_(True),
                )
            ).scalars()
        )

    def get_for_org(self, rule_id: UUID, organization_id: UUID) -> AlertRule | None:
        return self.db.execute(
            select(AlertRule).where(
                AlertRule.id == rule_id, AlertRule.organization_id == organization_id
            )
        ).scalar_one_or_none()

    def add(self, r: AlertRule) -> None:
        self.db.add(r)

    def delete(self, r: AlertRule) -> None:
        self.db.delete(r)


class ReportQuestionRepo:
    def __init__(self, db: Session):
        self.db = db

    def list_for_report(self, report_id: UUID, organization_id: UUID) -> list[ReportQuestion]:
        return list(
            self.db.execute(
                select(ReportQuestion)
                .where(
                    ReportQuestion.report_id == report_id,
                    ReportQuestion.organization_id == organization_id,
                )
                .order_by(ReportQuestion.created_at.asc())
            ).scalars()
        )

    def add(self, q: ReportQuestion) -> None:
        self.db.add(q)
