from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.config import Settings
from app.deps import get_current_user, get_db, get_jwt_secret, get_settings_dep
from app.models import Membership, User, Workspace
from app.schemas import LoginRequest, RegisterRequest, TokenResponse, UserOut
from app.security import create_access_token, hash_password, verify_password

router = APIRouter(prefix="/auth", tags=["auth"])

# Verified against when the email is unknown, so timing does not reveal which emails exist.
_DUMMY_HASH = hash_password("not-a-real-password")


@router.post("/register", response_model=TokenResponse, status_code=201)
def register(
    body: RegisterRequest,
    db: Session = Depends(get_db),
    secret: str = Depends(get_jwt_secret),
    settings: Settings = Depends(get_settings_dep),
) -> TokenResponse:
    if db.scalar(select(User).where(User.email == body.email)) is not None:
        raise HTTPException(status_code=409, detail="An account with this email already exists")

    user = User(email=body.email, password_hash=hash_password(body.password))
    workspace = Workspace(name=body.workspace_name or f"{body.email.split('@')[0]}'s workspace")
    db.add_all([user, workspace])
    try:
        db.flush()
        db.add(Membership(user_id=user.id, workspace_id=workspace.id, role="owner"))
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(
            status_code=409, detail="An account with this email already exists"
        ) from None

    token = create_access_token(str(user.id), secret, settings.jwt_expire_minutes)
    return TokenResponse(access_token=token)


@router.post("/login", response_model=TokenResponse)
def login(
    body: LoginRequest,
    request: Request,
    db: Session = Depends(get_db),
    secret: str = Depends(get_jwt_secret),
    settings: Settings = Depends(get_settings_dep),
) -> TokenResponse:
    limiter = request.app.state.login_limiter
    key = f"{request.client.host if request.client else ''}|{body.email}"
    if limiter.blocked(key):
        raise HTTPException(status_code=429, detail="Too many attempts. Try again in 15 minutes.")
    user = db.scalar(select(User).where(User.email == body.email))
    stored = user.password_hash if user else _DUMMY_HASH
    if not verify_password(body.password, stored) or user is None:
        limiter.fail(key)
        raise HTTPException(status_code=401, detail="Incorrect email or password")
    limiter.reset(key)
    token = create_access_token(str(user.id), secret, settings.jwt_expire_minutes)
    return TokenResponse(access_token=token)


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)) -> User:
    return user
