"""Structured logging and PII masking."""
from __future__ import annotations

import json
import logging
import re
from typing import Any

from app.observability.context import current_session_id, current_trace_id

_LOGGER = logging.getLogger("edu_cs")
_PHONE = re.compile(r"(?<!\d)1[3-9]\d{9}(?!\d)")
_EMAIL = re.compile(r"[\w.+-]+@[\w-]+\.[\w.-]+")
_SECRET = re.compile(r"(?i)(sk-[A-Za-z0-9_-]{4,}|Bearer\s+[A-Za-z0-9._-]+)")
_SENSITIVE_KEYS = re.compile(r"(?i)(phone|mobile|email|name|token|secret|api[_-]?key|password|authorization)")


def mask_phone(text: str) -> str:
    return _PHONE.sub(lambda m: m.group(0)[:3] + "****" + m.group(0)[-4:], text)


def mask_email(text: str) -> str:
    def repl(match: re.Match[str]) -> str:
        value = match.group(0)
        name, domain = value.split("@", 1)
        return name[:1] + "***@" + domain

    return _EMAIL.sub(repl, text)


def mask_pii(text: str) -> str:
    return _SECRET.sub("***", mask_email(mask_phone(text)))


def sanitize_fields(value: Any) -> Any:
    if isinstance(value, dict):
        sanitized: dict[str, Any] = {}
        for key, item in value.items():
            if _SENSITIVE_KEYS.search(str(key)):
                sanitized[key] = "***" if item is not None else None
            else:
                sanitized[key] = sanitize_fields(item)
        return sanitized
    if isinstance(value, list):
        return [sanitize_fields(x) for x in value]
    if isinstance(value, str):
        return mask_pii(value)
    return value


def log_event(level: str, event: str, fields: dict[str, Any] | None = None) -> None:
    payload = {
        "level": level.upper(),
        "event": event,
        "traceId": current_trace_id(),
        "sessionId": current_session_id(),
    }
    if fields:
        payload.update(sanitize_fields(fields))
    _LOGGER.log(getattr(logging, level.upper(), logging.INFO), json.dumps(payload, ensure_ascii=False))
