"""Auth service: signup (creates user + org atomically), login, refresh."""
import hashlib
import re
from datetime import datetime, timedelta, timezone
from uuid import uuid4

from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_token,
    hash_password,
    verify_password,
)
from app.models.refresh_token import RefreshToken
from app.models.user import User
from app.repositories.repos import OrganizationRepo, RefreshTokenRepo, UserRepo
from app.schemas.auth import LoginRequest, SignupRequest, TokenPair


class AuthError(Exception):
    pass


def _slugify(name: str) -> str:
    base = re.sub(r"[^a-z0-9]+", "-", name.lower()).strip("-") or "org"
    return base[:120]


def _hash_token(token: str) -> str:
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def _persist_refresh(db: Session, user: User, token: str) -> None:
    rt = RefreshToken(
        user_id=user.id,
        token_hash=_hash_token(token),
        expires_at=datetime.now(timezone.utc) + timedelta(days=settings.REFRESH_TOKEN_EXPIRE_DAYS),
    )
    RefreshTokenRepo(db).add(rt)


class AuthService:
    def __init__(self, db: Session):
        self.db = db
        self.users = UserRepo(db)
        self.orgs = OrganizationRepo(db)
        self.refresh_repo = RefreshTokenRepo(db)

    def signup(self, payload: SignupRequest) -> tuple[User, TokenPair]:
        if self.users.get_by_email(payload.email):
            raise AuthError("email_already_registered")

        slug_base = _slugify(payload.organization_name)
        slug = slug_base
        suffix = 1
        while self.orgs.slug_exists(slug):
            suffix += 1
            slug = f"{slug_base}-{suffix}"
            if suffix > 50:
                slug = f"{slug_base}-{uuid4().hex[:6]}"
                break

        org = self.orgs.create(name=payload.organization_name, slug=slug)
        user = self.users.create(
            email=payload.email,
            password_hash=hash_password(payload.password),
            full_name=payload.full_name,
            organization_id=org.id,
            role="owner",
        )

        access = create_access_token(sub=str(user.id), org_id=str(org.id))
        refresh = create_refresh_token(sub=str(user.id), org_id=str(org.id))
        _persist_refresh(self.db, user, refresh)
        self.db.commit()
        self.db.refresh(user)
        return user, TokenPair(access_token=access, refresh_token=refresh)

    def login(self, payload: LoginRequest) -> tuple[User, TokenPair]:
        user = self.users.get_by_email(payload.email)
        if not user or not user.is_active or not verify_password(payload.password, user.password_hash):
            raise AuthError("invalid_credentials")

        access = create_access_token(sub=str(user.id), org_id=str(user.organization_id))
        refresh = create_refresh_token(sub=str(user.id), org_id=str(user.organization_id))
        _persist_refresh(self.db, user, refresh)
        self.db.commit()
        return user, TokenPair(access_token=access, refresh_token=refresh)

    def refresh(self, refresh_token: str) -> TokenPair:
        try:
            claims = decode_token(refresh_token)
        except ValueError as e:
            raise AuthError("invalid_token") from e
        if claims.get("type") != "refresh":
            raise AuthError("invalid_token_type")

        stored = self.refresh_repo.get_by_hash(_hash_token(refresh_token))
        if not stored or stored.revoked or stored.expires_at < datetime.now(timezone.utc):
            raise AuthError("refresh_token_revoked_or_expired")

        # Rotate
        stored.revoked = True
        user = self.users.get(stored.user_id)
        if not user:
            raise AuthError("user_not_found")

        new_access = create_access_token(sub=str(user.id), org_id=str(user.organization_id))
        new_refresh = create_refresh_token(sub=str(user.id), org_id=str(user.organization_id))
        _persist_refresh(self.db, user, new_refresh)
        self.db.commit()
        return TokenPair(access_token=new_access, refresh_token=new_refresh)
