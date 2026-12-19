from __future__ import annotations

import hashlib
import hmac
import os
import time
from datetime import datetime
from http import HTTPStatus
from pathlib import Path

from fastapi import APIRouter, Depends, HTTPException, Request, Response
from fastapi.responses import HTMLResponse, JSONResponse
from pydantic import BaseModel, Field, model_validator
from sqlalchemy import delete, func, select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from ...core.logging import get_logger
from ...core.ratelimit import LoginLimiter, client_ip
from ...core.security import BRUKER_ID_RE, hash_password
from ...database import get_db
from ...models import GrapeComposition, InventoryLog, TastingNote, User, Wine, WineFoodPairing

COOKIE_NAME = "vin_drift"
COOKIE_PATH = "/api/drift"
COOKIE_TTL_SECONDS = 15 * 60
PRIVATE_HEADERS = {"X-Robots-Tag": "noindex, nofollow", "Cache-Control": "no-store"}
WINE_CHILDREN = (GrapeComposition, InventoryLog, TastingNote, WineFoodPairing)
PAGE = (Path(__file__).parent / "drift.html").read_text(encoding="utf-8")

logger = get_logger(__name__)
login_limiter = LoginLimiter()
router = APIRouter(include_in_schema=False)


def admin_secret() -> str:
    return os.getenv("ADMIN_SECRET", "").strip()


def is_drift_path(path: str) -> bool:
    return any(path == root or path.startswith(root + "/") for root in ("/drift", "/api/drift"))


async def drift_gate(request: Request, call_next):
    if not is_drift_path(request.url.path):
        return await call_next(request)
    if admin_secret():
        response = await call_next(request)
    else:
        response = JSONResponse({"detail": "Not Found"}, status_code=HTTPStatus.NOT_FOUND)
    response.headers.update(PRIVATE_HEADERS)
    return response


def _signature(secret: str, expires: int) -> bytes:
    key = hmac.new(secret.encode(), b"vin-drift-cookie-v1", hashlib.sha256).digest()
    return hmac.new(key, str(expires).encode(), hashlib.sha256).hexdigest().encode()


def issue_cookie(secret: str, now: float) -> str:
    expires = int(now) + COOKIE_TTL_SECONDS
    return f"{expires}.{_signature(secret, expires).decode()}"


def cookie_is_valid(value: str, secret: str, now: float) -> bool:
    expires, _, signature = value.partition(".")
    if not (expires.isascii() and expires.isdigit() and len(expires) <= 12) or int(expires) <= now:
        return False
    return hmac.compare_digest(signature.encode(), _signature(secret, int(expires)))


def require_admin(request: Request) -> None:
    value = request.cookies.get(COOKIE_NAME)
    if not value or not cookie_is_valid(value, admin_secret(), time.time()):
        raise HTTPException(status_code=HTTPStatus.UNAUTHORIZED, detail="Logg inn som admin.")


def require_json(request: Request) -> None:
    content_type = request.headers.get("content-type", "").split(";")[0].strip().lower()
    if content_type != "application/json":
        raise HTTPException(
            status_code=HTTPStatus.UNSUPPORTED_MEDIA_TYPE,
            detail="Content-Type må være application/json.",
        )


class AdminLoginRequest(BaseModel):
    secret: str = Field(min_length=1, max_length=512)


class CreateUserRequest(BaseModel):
    bruker_id: str = Field(min_length=3, max_length=80)
    password: str = Field(min_length=8, max_length=128)
    password_confirm: str = Field(min_length=8, max_length=128)

    @model_validator(mode="after")
    def validate_user(self) -> "CreateUserRequest":
        bruker_id = self.bruker_id.strip()
        if not BRUKER_ID_RE.match(bruker_id):
            raise ValueError(
                "Bruker-ID må være 3–80 tegn: bokstaver, tall, punktum, bindestrek eller understrek."
            )
        if self.password != self.password_confirm:
            raise ValueError("Passordene er ikke like.")
        self.bruker_id = bruker_id
        return self


class DeleteUserRequest(BaseModel):
    bruker_id: str = Field(min_length=1, max_length=80)


class UserSummary(BaseModel):
    id: int
    bruker_id: str
    created_at: datetime
    wine_count: int


@router.get("/drift", response_class=HTMLResponse)
def drift_page() -> str:
    return PAGE


@router.post("/api/drift/login", dependencies=[Depends(require_json), Depends(login_limiter.check)])
def admin_login(payload: AdminLoginRequest, request: Request, response: Response) -> dict[str, bool]:
    ip = client_ip(request)
    if not hmac.compare_digest(payload.secret.encode(), admin_secret().encode()):
        logger.warning("drift login failed ip=%s", ip)
        raise HTTPException(status_code=HTTPStatus.UNAUTHORIZED, detail="Feil admin-hemmelighet.")
    response.set_cookie(
        COOKIE_NAME,
        issue_cookie(admin_secret(), time.time()),
        max_age=COOKIE_TTL_SECONDS,
        path=COOKIE_PATH,
        secure=True,
        httponly=True,
        samesite="strict",
    )
    logger.info("drift login ok ip=%s", ip)
    return {"ok": True}


@router.post("/api/drift/logout", dependencies=[Depends(require_json)])
def admin_logout(request: Request, response: Response) -> dict[str, bool]:
    response.delete_cookie(COOKIE_NAME, path=COOKIE_PATH, secure=True, httponly=True, samesite="strict")
    logger.info("drift logout ip=%s", client_ip(request))
    return {"ok": True}


def _summaries(db: Session, *where) -> list[UserSummary]:
    rows = db.execute(
        select(User.id, User.bruker_id, User.created_at, func.count(Wine.id))
        .outerjoin(Wine, Wine.user_id == User.id)
        .where(*where)
        .group_by(User.id, User.bruker_id, User.created_at)
        .order_by(User.bruker_id)
    ).all()
    return [UserSummary(id=r[0], bruker_id=r[1], created_at=r[2], wine_count=r[3]) for r in rows]


@router.get("/api/drift/users", response_model=list[UserSummary], dependencies=[Depends(require_admin)])
def list_users(db: Session = Depends(get_db)) -> list[UserSummary]:
    return _summaries(db)


@router.post(
    "/api/drift/users",
    response_model=UserSummary,
    status_code=HTTPStatus.CREATED,
    dependencies=[Depends(require_json), Depends(require_admin)],
)
def create_user(payload: CreateUserRequest, request: Request, db: Session = Depends(get_db)) -> UserSummary:
    conflict = HTTPException(status_code=HTTPStatus.CONFLICT, detail="Denne bruker-ID-en er allerede i bruk.")
    if db.execute(select(User.id).where(User.bruker_id == payload.bruker_id)).first():
        raise conflict
    user = User(bruker_id=payload.bruker_id, password_hash=hash_password(payload.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise conflict
    logger.info("drift user created bruker_id=%s ip=%s", payload.bruker_id, client_ip(request))
    return _summaries(db, User.id == user.id)[0]


@router.delete(
    "/api/drift/users/{user_id}",
    status_code=HTTPStatus.NO_CONTENT,
    dependencies=[Depends(require_json), Depends(require_admin)],
)
def delete_user(user_id: int, payload: DeleteUserRequest, request: Request, db: Session = Depends(get_db)) -> Response:
    found = _summaries(db, User.id == user_id)
    if not found:
        raise HTTPException(status_code=HTTPStatus.NOT_FOUND, detail="Fant ikke brukeren.")
    target = found[0]
    if payload.bruker_id != target.bruker_id:
        raise HTTPException(status_code=HTTPStatus.BAD_REQUEST, detail="Bruker-ID-en stemmer ikke.")
    wine_ids = select(Wine.id).where(Wine.user_id == user_id)
    statements = [delete(model).where(model.wine_id.in_(wine_ids)) for model in WINE_CHILDREN] + [
        delete(TastingNote).where(TastingNote.user_id == user_id),
        delete(Wine).where(Wine.user_id == user_id),
        delete(User).where(User.id == user_id),
    ]
    for statement in statements:
        db.execute(statement, execution_options={"synchronize_session": False})
    db.commit()
    logger.info(
        "drift user deleted bruker_id=%s wines=%d ip=%s", target.bruker_id, target.wine_count, client_ip(request)
    )
    return Response(status_code=HTTPStatus.NO_CONTENT)
