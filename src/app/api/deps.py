"""FastAPI dependencies: identity, admin RBAC and common helpers."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Any

from fastapi import Depends, Header, Request
from sqlalchemy import text
from sqlalchemy.orm import Session

from app.api.errors import AppError
from app.db import fetch_one, get_db
from app.modules.session.tokens import AdminTokenService, SessionTokenService


@dataclass
class CurrentUser:
    user_id: int
    session_id: int


@dataclass
class CurrentAdmin:
    admin_id: int
    role: str
    display_name: str


def _bearer(authorization: str | None) -> str:
    if not authorization or not authorization.startswith("Bearer "):
        raise AppError("CS_UNAUTHORIZED")
    token = authorization[7:].strip()
    if not token:
        raise AppError("CS_UNAUTHORIZED")
    return token


def get_current_user(authorization: str | None = Header(default=None)) -> CurrentUser:
    claims = SessionTokenService().verify(_bearer(authorization))
    return CurrentUser(user_id=claims["user_id"], session_id=claims["session_id"])


def get_current_admin(db: Session = Depends(get_db),
                      authorization: str | None = Header(default=None)) -> CurrentAdmin:
    claims = AdminTokenService().verify(_bearer(authorization))
    row = fetch_one(db, "SELECT id, display_name, role, status FROM cs_admin_user WHERE id = :id",
                    {"id": claims["admin_id"]})
    if not row or row["status"] != "active":
        raise AppError("CS_UNAUTHORIZED", "管理员账号不存在或已停用")
    return CurrentAdmin(admin_id=int(row["id"]), role=row["role"], display_name=row["display_name"])


def require_roles(*roles: str):
    def dependency(admin: CurrentAdmin = Depends(get_current_admin)) -> CurrentAdmin:
        if roles and admin.role not in roles:
            raise AppError("CS_FORBIDDEN")
        return admin
    return dependency


def client_ip(request: Request) -> str | None:
    forwarded = request.headers.get("X-Forwarded-For")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else None


def session_for_user(db: Session, session_id: int, user_id: int) -> dict[str, Any]:
    row = fetch_one(
        db,
        "SELECT * FROM cs_session WHERE id = :id AND user_id = :user_id AND yn = 1",
        {"id": session_id, "user_id": user_id},
    )
    if not row:
        raise AppError("CS_SESSION_NOT_FOUND")
    if row["status"] != "active":
        raise AppError("CS_SESSION_CLOSED")
    return row
