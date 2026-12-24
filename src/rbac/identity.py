"""Authentication: bearer token verification and user loading (ARCHITECTURE_PLAN A4)."""
from __future__ import annotations

import hmac
import json
import threading
import time
from pathlib import Path
from typing import Protocol

from rbac.roles import Role
from rbac.tenant_scope import User


class AuthError(Exception):
    """Missing or invalid session → 401."""


class TokenVerifier(Protocol):
    def verify(self, token: str) -> str:
        """Returns verified email or raises AuthError."""


class UserDirectory(Protocol):
    def get(self, email: str) -> User | None: ...


class StaticTokenVerifier:
    """Development/testing only. config.py prevents usage when APP_ENV=production."""

    def __init__(self, tokens: dict[str, str]):
        self._tokens = dict(tokens)

    @classmethod
    def from_file(cls, path: str | Path) -> "StaticTokenVerifier":
        return cls(json.loads(Path(path).read_text(encoding="utf-8")))

    def verify(self, token: str) -> str:
        for known, email in self._tokens.items():
            if hmac.compare_digest(known.encode(), token.encode()):
                return email
        raise AuthError("Token inválido")


class GoogleIdTokenVerifier:
    """Verifies Google ID Tokens (signature, expiration, audience, and verified email)."""

    def __init__(self, audience: str):
        if not audience:
            raise ValueError("GOOGLE_OAUTH_AUDIENCE es obligatorio con AUTH_MODE=google")
        self._audience = audience

    def verify(self, token: str) -> str:
        from google.auth.transport import requests as g_requests
        from google.oauth2 import id_token

        try:
            claims = id_token.verify_oauth2_token(token, g_requests.Request(), self._audience)
        except Exception as exc:  # firma/expiración/audiencia inválidas
            raise AuthError("Token de Google inválido") from exc
        if not claims.get("email") or not claims.get("email_verified"):
            raise AuthError("El token no trae un email verificado")
        return str(claims["email"]).lower()


class InMemoryUserDirectory:
    def __init__(self, users: list[User]):
        self._users = {u.email.lower(): u for u in users}

    @classmethod
    def from_file(cls, path: str | Path) -> "InMemoryUserDirectory":
        raw = json.loads(Path(path).read_text(encoding="utf-8"))
        return cls([User(email=u["email"], role=Role(u["rol"]), vkorgs=frozenset(u.get("vkorgs", []))) for u in raw])

    def get(self, email: str) -> User | None:
        return self._users.get(email.lower())


class BigQueryUserDirectory:
    """Reads alen_app_security.usuarios + usuario_vkorg, with short TTL cache."""

    SQL = """
        SELECT u.email, u.rol, ARRAY_AGG(uv.vkorg IGNORE NULLS) AS vkorgs
        FROM `alen_app_security.usuarios` AS u
        LEFT JOIN `alen_app_security.usuario_vkorg` AS uv ON LOWER(uv.email) = LOWER(u.email)
        WHERE LOWER(u.email) = LOWER(@email) AND u.activo
        GROUP BY u.email, u.rol
    """

    def __init__(self, client, ttl_seconds: int = 60):
        self._client = client
        self._ttl = ttl_seconds
        self._cache: dict[str, tuple[float, User | None]] = {}
        self._lock = threading.Lock()

    def get(self, email: str) -> User | None:
        key = email.lower()
        with self._lock:
            hit = self._cache.get(key)
            if hit and hit[0] > time.monotonic():
                return hit[1]
        from google.cloud import bigquery

        cfg = bigquery.QueryJobConfig(query_parameters=[bigquery.ScalarQueryParameter("email", "STRING", key)])
        rows = list(self._client.query(self.SQL, job_config=cfg).result())
        user = None
        if rows:
            r = rows[0]
            user = User(email=r["email"], role=Role(r["rol"]), vkorgs=frozenset(r["vkorgs"] or []))
        with self._lock:
            self._cache[key] = (time.monotonic() + self._ttl, user)
        return user


def authenticate(authorization: str | None, verifier: TokenVerifier, directory: UserDirectory) -> User:
    if not authorization or not authorization.lower().startswith("bearer "):
        raise AuthError("Falta el encabezado Authorization: Bearer <token>")
    token = authorization[7:].strip()
    if not token:
        raise AuthError("Token vacío")
    email = verifier.verify(token)
    user = directory.get(email)
    if user is None:
        raise AuthError("Usuario no registrado o inactivo")
    return user
