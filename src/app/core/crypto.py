"""Symmetric encryption for model API keys (MVP).

The key is derived from the admin JWT secret. In production, use a dedicated
secret manager / KMS key and rotate it; never store plaintext keys.
"""
from __future__ import annotations

import base64
import hashlib

from cryptography.fernet import Fernet, InvalidToken

from app.config import get_settings


def _fernet() -> Fernet:
    secret = get_settings().cs_admin_jwt_secret.encode("utf-8")
    key = base64.urlsafe_b64encode(hashlib.sha256(secret).digest())
    return Fernet(key)


def encrypt_secret(value: str) -> str:
    if not value:
        return ""
    token = _fernet().encrypt(value.encode("utf-8")).decode("ascii")
    return "enc:v1:" + token


def decrypt_secret(value: str | None) -> str | None:
    if not value:
        return None
    if not value.startswith("enc:v1:"):
        return None
    try:
        return _fernet().decrypt(value[7:].encode("ascii")).decode("utf-8")
    except (InvalidToken, ValueError):
        return None


def mask_secret(value: str | None) -> str:
    plain = decrypt_secret(value)
    if plain:
        return "••••••••" + plain[-4:]
    return "••••••••"
