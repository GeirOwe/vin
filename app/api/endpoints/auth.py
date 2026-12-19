from __future__ import annotations

from http import HTTPStatus

from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy import select
from sqlalchemy.orm import Session

from ...core.logging import get_logger
from ...core.ratelimit import LoginLimiter, client_ip
from ...core.security import create_access_token, get_current_user, verify_password
from ...database import get_db
from ...models import User
from ...schemas_auth import AuthResponse, LoginRequest, MeResponse

router = APIRouter(prefix="/api/auth", tags=["auth"])
logger = get_logger(__name__)
login_limiter = LoginLimiter()


@router.post("/login", response_model=AuthResponse, dependencies=[Depends(login_limiter.check)])
def login(payload: LoginRequest, request: Request, db: Session = Depends(get_db)) -> AuthResponse:
    bruker_id = payload.bruker_id.strip()
    user = db.execute(select(User).where(User.bruker_id == bruker_id)).scalar_one_or_none()
    if user is None or not verify_password(payload.password, user.password_hash):
        logger.warning("auth login failed ip=%s", client_ip(request))
        raise HTTPException(
            status_code=HTTPStatus.UNAUTHORIZED,
            detail="Ugyldig bruker-ID eller passord.",
        )
    token = create_access_token(user_id=user.id, bruker_id=user.bruker_id)
    return AuthResponse(access_token=token, bruker_id=user.bruker_id)


@router.get("/me", response_model=MeResponse)
def me(current_user: User = Depends(get_current_user)) -> MeResponse:
    return MeResponse(id=current_user.id, bruker_id=current_user.bruker_id)
