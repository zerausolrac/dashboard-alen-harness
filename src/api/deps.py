"""FastAPI dependencies: authentication → authorization → tenant scope."""
from __future__ import annotations

from dataclasses import dataclass
from typing import Annotated, Callable

from fastapi import Depends, Header, Request

from api.config import Settings
from api.core.bigquery_client import QueryRunner
from api.core.storage import ExportStorage
from api.core.tenant_query import TenantQuery
from rbac.audit import AuditSink
from rbac.identity import TokenVerifier, UserDirectory, authenticate
from rbac.permissions import Permission
from rbac.policy import authorize
from rbac.tenant_scope import TenantScope, User, resolve_scope


@dataclass
class Container:
    settings: Settings
    verifier: TokenVerifier
    directory: UserDirectory
    audit: AuditSink
    runner: QueryRunner
    storage: ExportStorage

    @property
    def tenant_query(self) -> TenantQuery:
        return TenantQuery(self.runner)


def get_container(request: Request) -> Container:
    return request.app.state.container


def _audit_ctx(request: Request) -> dict:
    if not hasattr(request.state, "audit"):
        request.state.audit = {}
    return request.state.audit


def current_user(
    request: Request,
    container: Annotated[Container, Depends(get_container)],
    authorization: Annotated[str | None, Header()] = None,
) -> User:
    user = authenticate(authorization, container.verifier, container.directory)
    ctx = _audit_ctx(request)
    ctx.update(email=user.email, rol=user.role.value)
    return user


def require(permission: Permission) -> Callable[..., User]:
    def _dep(request: Request, user: Annotated[User, Depends(current_user)]) -> User:
        _audit_ctx(request)["permiso"] = permission.value
        authorize(user, permission)
        return user

    _dep.__name__ = f"require_{permission.value.lower()}"
    return _dep


def scope_for(request: Request, user: User, canal: str | None, vkorg: str | None) -> TenantScope:
    scope = resolve_scope(user, canal=canal, vkorg=vkorg)
    _audit_ctx(request)["vkorgs"] = list(scope.vkorgs)
    return scope
