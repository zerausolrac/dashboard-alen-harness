"""AlEn Analytics Hub — API.

Development:
    AUTH_MODE=static STATIC_TOKENS_FILE=... USER_DIRECTORY=file USERS_FILE=... AUDIT_SINK=log \
    GCP_PROJECT_ID=... uvicorn --app-dir src api.main:app --reload
"""
from __future__ import annotations

import logging

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from api.config import Settings, load_settings
from api.core.errors import install_error_handlers
from api.deps import Container
from api.routers import ai, exports, logistics, me, sales, supply
from rbac.audit import AuditEvent
from rbac.endpoint_policy import API_PREFIX

log = logging.getLogger("alen.api")


def build_container(settings: Settings) -> Container:
    from google.cloud import bigquery, storage

    from api.core.bigquery_client import BigQueryRunner
    from api.core.storage import GcsExportStorage
    from rbac.audit import BigQueryAuditSink, LoggingAuditSink
    from rbac.identity import (BigQueryUserDirectory, GoogleIdTokenVerifier, InMemoryUserDirectory,
                               StaticTokenVerifier)

    bq = bigquery.Client(project=settings.gcp_project or None, location=settings.bq_location)
    verifier = (StaticTokenVerifier.from_file(settings.static_tokens_file) if settings.auth_mode == "static"
                else GoogleIdTokenVerifier(settings.google_audience))
    directory = (InMemoryUserDirectory.from_file(settings.users_file) if settings.user_directory == "file"
                 else BigQueryUserDirectory(bq))
    audit = LoggingAuditSink() if settings.audit_sink == "log" else BigQueryAuditSink(bq)
    return Container(settings=settings, verifier=verifier, directory=directory, audit=audit,
                     runner=BigQueryRunner(bq, max_bytes_billed=settings.max_bytes_billed,
                                           location=settings.bq_location),
                     storage=GcsExportStorage(storage.Client(project=settings.gcp_project or None)))


def _resultado(status: int) -> str:
    if status < 400:
        return "PERMITIDO"
    return {401: "NO_AUTENTICADO", 403: "DENEGADO"}.get(status, "ERROR")


def create_app(container: Container | None = None) -> FastAPI:
    if container is None:
        container = build_container(load_settings())
    app = FastAPI(title="AlEn Analytics Hub API", version="1.0.0",
                  description="Contrato: specs/SPEC.md §7 y §11")
    app.state.container = container
    install_error_handlers(app)

    if container.settings.cors_origins:
        app.add_middleware(CORSMiddleware, allow_origins=list(container.settings.cors_origins),
                           allow_methods=["GET", "POST"], allow_headers=["Authorization", "Content-Type"])

    @app.middleware("http")
    async def audit_middleware(request: Request, call_next):
        response = await call_next(request)
        if request.url.path.startswith(API_PREFIX):
            ctx = getattr(request.state, "audit", {})
            route_path = getattr(request.scope.get("route"), "path", None)
            if route_path and not route_path.startswith(API_PREFIX):
                route_path = API_PREFIX + route_path  # routers incluidos reportan la ruta sin prefijo
            container.audit.record(AuditEvent(
                metodo=request.method, endpoint=route_path or request.url.path,
                status_code=response.status_code, resultado=_resultado(response.status_code),
                email=ctx.get("email"), rol=ctx.get("rol"), permiso=ctx.get("permiso"),
                vkorgs=ctx.get("vkorgs", [])))
        return response

    for r in (me.router, sales.router, supply.router, logistics.router, ai.router, exports.router):
        app.include_router(r, prefix=API_PREFIX)

    @app.get("/healthz", include_in_schema=False)
    def healthz():
        return {"status": "ok"}

    return app


def __getattr__(name: str):  # `uvicorn api.main:app` construye la app de forma perezosa
    if name == "app":
        globals()["app"] = create_app()
        return globals()["app"]
    raise AttributeError(name)
