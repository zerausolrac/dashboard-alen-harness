"""DR-5 — CSV Export. Up to 50,000 rows waits for result; above that enqueues and returns queued."""
from __future__ import annotations

import re
import uuid

from api.config import Settings
from api.core.bigquery_client import ExportJobStatus, QueryRunner
from api.core.errors import DataSourceError, NotFoundError
from api.core.storage import ExportStorage
from api.core.tenant_query import TenantQuery
from api.repositories import export_repo
from api.schemas.exports import ExportRequest, ExportResponse
from rbac.tenant_scope import TenantScope, User

_BUCKET_RE = re.compile(r"^[a-z0-9][a-z0-9._-]{1,61}[a-z0-9]$")
SYNC_WAIT_SECONDS = 90


def _status(js: ExportJobStatus) -> str:
    if js.state == "DONE":
        return "failed" if js.error else "ready"
    return "running" if js.state == "RUNNING" else "queued"


def _prefix(settings: Settings, job_id: str) -> str:
    if not settings.export_bucket or not _BUCKET_RE.match(settings.export_bucket):
        raise DataSourceError("EXPORT_BUCKET no configurado o inválido")
    return f"gs://{settings.export_bucket}/exports/{job_id}/"


def create_export(tq: TenantQuery, runner: QueryRunner, storage: ExportStorage, settings: Settings,
                  user: User, scope: TenantScope, req: ExportRequest) -> ExportResponse:
    name, params = export_repo.export_query(req.vista, req.filtros)
    sql, full_params = tq.sql_and_params(name, scope, params)

    count_rows = runner.run(f"SELECT COUNT(*) AS n FROM (\n{sql}\n)", full_params, label="export_count")
    row_count = int(count_rows[0]["n"]) if count_rows else 0

    job_id = uuid.uuid4().hex
    prefix = _prefix(settings, job_id)  # job_id es hex generado en servidor; el bucket se validó
    export_sql = (f"EXPORT DATA OPTIONS (uri = '{prefix}part-*.csv', format = 'CSV', overwrite = true, "
                  f"header = true) AS\n{sql}")
    bq_job_id = runner.start(export_sql, full_params, label="export_data")

    asincrono = row_count > settings.export_sync_max_rows
    status = "queued"
    archivos: list[str] = []
    if not asincrono:
        status = _status(runner.wait(bq_job_id, timeout=SYNC_WAIT_SECONDS))
        if status == "ready":
            archivos = storage.signed_urls(prefix, settings.signed_url_minutes)

    export_repo.insert_job(runner, job_id=job_id, email=user.email, vista=req.vista.value,
                           filtros={**req.filtros.model_dump(mode="json"), "vkorgs": list(scope.vkorgs)},
                           formato=req.formato, status=status, row_count=row_count,
                           bq_job_id=bq_job_id, gcs_uri=prefix)
    mensaje = None
    if asincrono:
        mensaje = (f"El dataset tiene {row_count:,} filas (> {settings.export_sync_max_rows:,}); "
                   "el export corre en segundo plano. Consulta GET /api/v1/exports/{job_id}.")
    return ExportResponse(job_id=job_id, status=status, download_url=archivos[0] if archivos else None,
                          archivos=archivos, row_count=row_count, mensaje=mensaje)


def get_export(runner: QueryRunner, storage: ExportStorage, settings: Settings, user: User,
               job_id: str) -> ExportResponse:
    row = export_repo.get_job(runner, job_id, user.email)  # solo el creador (SPEC §11 E2)
    if not row:
        raise NotFoundError("Export no encontrado")
    status = _status(runner.job_status(row["bq_job_id"]))
    archivos = storage.signed_urls(row["gcs_uri"], settings.signed_url_minutes) if status == "ready" else []
    return ExportResponse(job_id=job_id, status=status, download_url=archivos[0] if archivos else None,
                          archivos=archivos, row_count=row.get("row_count"))
