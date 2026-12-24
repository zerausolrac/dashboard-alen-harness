"""Exports: SQL per view (with tenant filter) and tracking in alen_app_security.export_jobs."""
from __future__ import annotations

import json
from datetime import date, datetime, timezone

from api.core.bigquery_client import QueryParam as P
from api.core.bigquery_client import QueryRunner
from api.schemas.exports import ExportFilters, VistaExport


def _canal(f: ExportFilters) -> str | None:
    return None if f.canal.value == "ALL" else f.canal.value


def _mes(f: ExportFilters) -> date | None:
    return date.fromisoformat(f"{f.month}-01") if f.month else None


def _enum(v):
    return v.value if v is not None else None


def export_query(vista: VistaExport, f: ExportFilters) -> tuple[str, list[P]]:
    """SQL file name and exact parameters referenced by that SQL (excluding @vkorgs)."""
    if vista is VistaExport.venta_diaria:
        return "export_venta_diaria", [
            P("start_date", "DATE", f.start_date), P("end_date", "DATE", f.end_date), P("canal", "STRING", _canal(f)),
            P("marca", "STRING", f.marca), P("region", "STRING", _enum(f.region))]
    if vista is VistaExport.cross_sell:
        return "export_cross_sell", [P("canal", "STRING", _canal(f)), P("marca", "STRING", f.marca)]
    if vista is VistaExport.abastecimiento:
        return "export_abastecimiento", [
            P("canal", "STRING", _canal(f)), P("werks", "STRING", f.werks),
            P("estatus_abasto", "STRING", _enum(f.estatus_abasto)), P("linea_negocio", "STRING", _enum(f.linea_negocio))]
    return "export_rutas", [
        P("canal", "STRING", _canal(f)), P("region", "STRING", _enum(f.region)), P("mes", "DATE", _mes(f))]


INSERT_JOB = """
INSERT INTO `alen_app_security.export_jobs`
  (job_id, email, vista, filtros_json, formato, status, row_count, bq_job_id, gcs_uri, creado_en, actualizado_en)
VALUES (@job_id, @email, @vista, @filtros_json, @formato, @status, @row_count, @bq_job_id, @gcs_uri,
        CURRENT_TIMESTAMP(), CURRENT_TIMESTAMP())
"""

GET_JOB = """
SELECT job_id, email, vista, status, row_count, bq_job_id, gcs_uri
FROM `alen_app_security.export_jobs`
WHERE job_id = @job_id AND LOWER(email) = LOWER(@email)
LIMIT 1
"""


def insert_job(runner: QueryRunner, *, job_id: str, email: str, vista: str, filtros: dict, formato: str,
               status: str, row_count: int, bq_job_id: str, gcs_uri: str) -> None:
    runner.run(INSERT_JOB, [
        P("job_id", "STRING", job_id), P("email", "STRING", email), P("vista", "STRING", vista),
        P("filtros_json", "STRING", json.dumps(filtros, default=str, ensure_ascii=False)),
        P("formato", "STRING", formato), P("status", "STRING", status), P("row_count", "INT64", row_count),
        P("bq_job_id", "STRING", bq_job_id), P("gcs_uri", "STRING", gcs_uri)], label="export_jobs_insert")


def get_job(runner: QueryRunner, job_id: str, email: str) -> dict | None:
    rows = runner.run(GET_JOB, [P("job_id", "STRING", job_id), P("email", "STRING", email)], label="export_jobs_get")
    return rows[0] if rows else None


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()
