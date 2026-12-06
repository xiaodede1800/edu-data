"""Opaque signed session tokens and admin JWTs."""
from __future__ import annotations

import uuid
from datetime import datetime, timedelta, timezone
from typing import Any

import jwt

from app.api.errors import AppError
from app.config import get_settings


class SessionTokenService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.secret = self.settings.cs_session_token_secret
        self.ttl = timedelta(hours=self.settings.cs_session_token_ttl_hours)

    def issue(self, user_id: int, session_id: int) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(user_id),
            "sid": str(session_id),
            "type": "session",
            "iat": int(now.timestamp()),
            "exp": int((now + self.ttl).timestamp()),
            "jti": uuid.uuid4().hex,
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def verify(self, token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
        except jwt.ExpiredSignatureError as exc:
            raise AppError("CS_UNAUTHORIZED", "会话 token 已过期") from exc
        except jwt.PyJWTError as exc:
            raise AppError("CS_UNAUTHORIZED", "会话 token 无效") from exc
        if payload.get("type") != "session" or not payload.get("sub") or not payload.get("sid"):
            raise AppError("CS_UNAUTHORIZED", "会话 token 无效")
        return {"user_id": int(payload["sub"]), "session_id": int(payload["sid"]),
                "exp": payload.get("exp"), "jti": payload.get("jti")}

    def refresh(self, token: str) -> str:
        claims = self.verify(token)
        return self.issue(claims["user_id"], claims["session_id"])


class AdminTokenService:
    def __init__(self) -> None:
        self.settings = get_settings()
        self.secret = self.settings.cs_admin_jwt_secret
        self.ttl = timedelta(hours=self.settings.cs_admin_jwt_ttl_hours)

    def issue(self, admin_id: int, role: str) -> str:
        now = datetime.now(timezone.utc)
        payload = {
            "sub": str(admin_id),
            "role": role,
            "type": "admin",
            "iat": int(now.timestamp()),
            "exp": int((now + self.ttl).timestamp()),
            "jti": uuid.uuid4().hex,
        }
        return jwt.encode(payload, self.secret, algorithm="HS256")

    def verify(self, token: str) -> dict[str, Any]:
        try:
            payload = jwt.decode(token, self.secret, algorithms=["HS256"])
        except jwt.ExpiredSignatureError as exc:
            raise AppError("CS_UNAUTHORIZED", "登录已过期") from exc
        except jwt.PyJWTError as exc:
            raise AppError("CS_UNAUTHORIZED", "登录凭证无效") from exc
        if payload.get("type") != "admin" or not payload.get("sub"):
            raise AppError("CS_UNAUTHORIZED", "登录凭证无效")
        return {"admin_id": int(payload["sub"]), "role": payload.get("role", "operator")}
