"""Shared FastAPI dependencies: DB session, current user, current organization."""
from dataclasses import dataclass
from uuid import UUID

from fastapi import Depends, HTTPException, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import decode_token
from app.db.session import get_db
from app.models.organization import Organization
from app.models.user import User
from app.repositories.repos import OrganizationRepo, UserRepo

oauth2_scheme = OAuth2PasswordBearer(tokenUrl=f"{settings.API_V1_PREFIX}/auth/login", auto_error=False)


@dataclass
class TenantContext:
    user: User
    organization: Organization


def get_current_context(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> TenantContext:
    if not token:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "missing_token")
    try:
        claims = decode_token(token)
    except ValueError as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_token") from e

    if claims.get("type") != "access":
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "wrong_token_type")

    try:
        user_id = UUID(claims["sub"])
        org_id = UUID(claims["org_id"])
    except (KeyError, ValueError) as e:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "invalid_claims") from e

    user = UserRepo(db).get(user_id)
    if not user or not user.is_active or user.organization_id != org_id:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "user_not_found")

    org = OrganizationRepo(db).get(org_id)
    if not org:
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "organization_not_found")

    return TenantContext(user=user, organization=org)
