import uuid
from collections.abc import Iterator

import jwt
from fastapi import Depends, HTTPException, Request
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import Settings
from app.models import Brand, Membership, User
from app.security import decode_access_token

bearer = HTTPBearer(auto_error=False)

MIN_SECRET_LENGTH = 32


def get_settings_dep(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    factory = request.app.state.session_factory
    if factory is None:
        raise HTTPException(status_code=503, detail="Database is not configured")
    with factory() as session:
        yield session


def get_jwt_secret(settings: Settings = Depends(get_settings_dep)) -> str:
    secret = settings.jwt_secret
    if not secret or len(secret) < MIN_SECRET_LENGTH:
        raise HTTPException(
            status_code=503,
            detail=f"JWT_SECRET must be set to at least {MIN_SECRET_LENGTH} characters",
        )
    return secret


def get_current_user(
    credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
    db: Session = Depends(get_db),
    secret: str = Depends(get_jwt_secret),
) -> User:
    unauthorized = HTTPException(
        status_code=401,
        detail="Not authenticated",
        headers={"WWW-Authenticate": "Bearer"},
    )
    if credentials is None:
        raise unauthorized
    try:
        payload = decode_access_token(credentials.credentials, secret)
        user_id = uuid.UUID(payload["sub"])
    except (jwt.PyJWTError, KeyError, ValueError):
        raise unauthorized from None
    user = db.get(User, user_id)
    if user is None:
        raise unauthorized
    return user


def get_membership(
    workspace_id: uuid.UUID,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
) -> Membership:
    """Workspace isolation: callers only ever see workspaces they belong to.

    Non-members get 404, not 403, so the existence of a workspace is not revealed.
    """
    membership = db.get(Membership, (user.id, workspace_id))
    if membership is None:
        raise HTTPException(status_code=404, detail="Workspace not found")
    return membership


def get_brand(
    brand_id: uuid.UUID,
    membership: Membership = Depends(get_membership),
    db: Session = Depends(get_db),
) -> Brand:
    """A brand is only reachable through the workspace it belongs to."""
    brand = db.scalar(
        select(Brand).where(Brand.id == brand_id, Brand.workspace_id == membership.workspace_id)
    )
    if brand is None:
        raise HTTPException(status_code=404, detail="Brand not found")
    return brand
