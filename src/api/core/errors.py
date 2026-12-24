"""Uniform error envelope: {"error": {"code", "message"}}."""
from fastapi import FastAPI, Request
from fastapi.exceptions import RequestValidationError
from fastapi.responses import JSONResponse

from rbac.identity import AuthError
from rbac.policy import PermissionDenied
from rbac.tenant_scope import InvalidTenantRequest, TenantAccessError


class DataSourceError(Exception):
    """BigQuery / GCS failure → 503 (frontend displays a retry banner)."""


class NotFoundError(Exception):
    pass


class BadRequestError(ValueError):
    pass


def _err(status: int, code: str, message: str) -> JSONResponse:
    return JSONResponse(status_code=status, content={"error": {"code": code, "message": message}})


def install_error_handlers(app: FastAPI) -> None:
    @app.exception_handler(AuthError)
    async def _auth(_: Request, exc: AuthError):
        return _err(401, "UNAUTHENTICATED", str(exc))

    @app.exception_handler(PermissionDenied)
    async def _perm(_: Request, exc: PermissionDenied):
        return _err(403, "FORBIDDEN", str(exc))

    @app.exception_handler(TenantAccessError)
    async def _tenant(_: Request, exc: TenantAccessError):
        return _err(403, "TENANT_FORBIDDEN", str(exc))

    @app.exception_handler(InvalidTenantRequest)
    async def _invalid_tenant(_: Request, exc: InvalidTenantRequest):
        return _err(422, "INVALID_TENANT", str(exc))

    @app.exception_handler(BadRequestError)
    async def _bad(_: Request, exc: BadRequestError):
        return _err(422, "INVALID_REQUEST", str(exc))

    @app.exception_handler(RequestValidationError)
    async def _validation(_: Request, exc: RequestValidationError):
        msg = "; ".join(f"{'.'.join(str(p) for p in e['loc'][1:])}: {e['msg']}" for e in exc.errors())
        return _err(422, "INVALID_REQUEST", msg or "Parámetros inválidos")

    @app.exception_handler(NotFoundError)
    async def _nf(_: Request, exc: NotFoundError):
        return _err(404, "NOT_FOUND", str(exc))

    @app.exception_handler(DataSourceError)
    async def _ds(_: Request, exc: DataSourceError):
        return _err(503, "DATA_SOURCE_UNAVAILABLE", str(exc) or "Fuente de datos no disponible")
