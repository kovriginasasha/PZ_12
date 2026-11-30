"""Пароли и выдача токенов."""
import hashlib
import hmac
import os
from datetime import datetime, timedelta, timezone

import jwt

from auth_utils import ALGORITHM, SECRET_KEY

TOKEN_HOURS = 8
ITERATIONS = 200_000


def hash_password(password: str) -> str:
    """Пароль в базе не хранится: сохраняем соль и результат хеширования.
    Вид записи: соль$хеш (оба в шестнадцатеричном виде)."""
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, ITERATIONS)
    return salt.hex() + "$" + digest.hex()


def verify_password(password: str, stored: str) -> bool:
    salt_hex, digest_hex = stored.split("$")
    digest = hashlib.pbkdf2_hmac("sha256", password.encode(), bytes.fromhex(salt_hex), ITERATIONS)
    return hmac.compare_digest(digest.hex(), digest_hex)  # сравнение без утечки по времени


def create_token(user_id: int, name: str, role: str) -> str:
    payload = {
        "sub": str(user_id),   # кто это
        "name": name,
        "role": role,
        "exp": datetime.now(timezone.utc) + timedelta(hours=TOKEN_HOURS),  # срок жизни
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)
