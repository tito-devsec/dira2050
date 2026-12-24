"""Admin authentication: scrypt password hashes, signed session cookie, CSRF tokens."""

from __future__ import annotations

import base64
import hashlib
import hmac
import os
import secrets
import time
from collections import defaultdict, deque

from fastapi import HTTPException, Request
from sqlalchemy import select

from ..db.models import AdminUser

_N, _R, _P = 2**14, 8, 1
_failures: dict[str, deque[float]] = defaultdict(deque)
MAX_FAILURES, WINDOW = 6, 300.0


class LoginRequired(Exception):
    pass


def hash_password(password: str) -> str:
    salt = os.urandom(16)
    digest = hashlib.scrypt(password.encode("utf-8"), salt=salt, n=_N, r=_R, p=_P, dklen=32)
    return f"scrypt${_N}${_R}${_P}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"


def verify_password(password: str, stored: str) -> bool:
    try:
        algo, n, r, p, salt_b64, digest_b64 = stored.split("$")
        if algo != "scrypt":
            return False
        digest = hashlib.scrypt(password.encode("utf-8"), salt=base64.b64decode(salt_b64), n=int(n), r=int(r), p=int(p), dklen=32)
        return hmac.compare_digest(digest, base64.b64decode(digest_b64))
    except (ValueError, TypeError):
        return False


def csrf_token(request: Request) -> str:
    token = request.session.get("csrf")
    if not token:
        token = secrets.token_urlsafe(32)
        request.session["csrf"] = token
    return token


def check_csrf(request: Request, token: str | None) -> None:
    expected = request.session.get("csrf")
    if not expected or not token or not hmac.compare_digest(expected, token):
        raise HTTPException(status_code=403, detail="CSRF token mismatch — refresh the page and try again")


def throttle(ip: str) -> None:
    now = time.monotonic()
    q = _failures[ip]
    while q and now - q[0] > WINDOW:
        q.popleft()
    if len(q) >= MAX_FAILURES:
        raise HTTPException(status_code=429, detail="Majaribio mengi mno. Subiri dakika 5.")


def record_failure(ip: str) -> None:
    _failures[ip].append(time.monotonic())


async def current_admin(request: Request) -> AdminUser:
    admin_id = request.session.get("admin_id")
    if not admin_id:
        raise LoginRequired()
    async with request.app.state.rt.sessions() as session:
        admin = (await session.execute(select(AdminUser).where(AdminUser.id == admin_id, AdminUser.is_active.is_(True)))).scalar_one_or_none()
    if admin is None:
        request.session.clear()
        raise LoginRequired()
    return admin
