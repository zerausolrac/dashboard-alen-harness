"""BigQuery access: parameterized queries only, with byte limits and labels."""
from __future__ import annotations

import logging
from dataclasses import dataclass
from datetime import date, datetime
from decimal import Decimal
from typing import Any, Protocol

from api.core.errors import DataSourceError

log = logging.getLogger("alen.bigquery")


@dataclass(frozen=True)
class QueryParam:
    name: str
    type_: str  # STRING | INT64 | FLOAT64 | DATE | BOOL
    value: Any
    array: bool = False


@dataclass(frozen=True)
class ExportJobStatus:
    state: str               # PENDING | RUNNING | DONE
    error: str | None = None


class QueryRunner(Protocol):
    def run(self, sql: str, params: list[QueryParam], *, label: str) -> list[dict]: ...
    def start(self, sql: str, params: list[QueryParam], *, label: str) -> str: ...
    def wait(self, job_id: str, timeout: float) -> ExportJobStatus: ...
    def job_status(self, job_id: str) -> ExportJobStatus: ...


def _to_json(value: Any) -> Any:
    if isinstance(value, Decimal):
        return float(value)
    if isinstance(value, (date, datetime)):
        return value.isoformat()
    if isinstance(value, list):
        return [_to_json(v) for v in value]
    if isinstance(value, dict):
        return {k: _to_json(v) for k, v in value.items()}
    return value


class BigQueryRunner:
    def __init__(self, client, *, max_bytes_billed: int, location: str):
        self._client = client
        self._max_bytes = max_bytes_billed
        self._location = location

    def _config(self, params: list[QueryParam], label: str):
        from google.cloud import bigquery

        qp = []
        for p in params:
            if p.array:
                qp.append(bigquery.ArrayQueryParameter(p.name, p.type_, list(p.value)))
            else:
                qp.append(bigquery.ScalarQueryParameter(p.name, p.type_, p.value))
        return bigquery.QueryJobConfig(
            query_parameters=qp,
            maximum_bytes_billed=self._max_bytes,
            labels={"app": "alen-analytics-hub", "endpoint": label.replace("_", "-")[:63]},
        )

    def run(self, sql: str, params: list[QueryParam], *, label: str) -> list[dict]:
        try:
            job = self._client.query(sql, job_config=self._config(params, label), location=self._location)
            return [_to_json(dict(row.items())) for row in job.result()]
        except Exception as exc:  # google.api_core.exceptions.*
            log.exception("BigQuery query failed (%s)", label)
            raise DataSourceError("Error al consultar BigQuery") from exc

    def start(self, sql: str, params: list[QueryParam], *, label: str) -> str:
        try:
            job = self._client.query(sql, job_config=self._config(params, label), location=self._location)
            return job.job_id
        except Exception as exc:
            log.exception("BigQuery job start failed (%s)", label)
            raise DataSourceError("No se pudo iniciar el trabajo en BigQuery") from exc

    def wait(self, job_id: str, timeout: float) -> ExportJobStatus:
        try:
            job = self._client.get_job(job_id, location=self._location)
            job.result(timeout=timeout)
        except Exception:  # timeout o error del job: se reporta por job_status
            pass
        return self.job_status(job_id)

    def job_status(self, job_id: str) -> ExportJobStatus:
        try:
            job = self._client.get_job(job_id, location=self._location)
        except Exception as exc:
            raise DataSourceError("No se pudo consultar el trabajo en BigQuery") from exc
        err = job.error_result.get("message") if job.error_result else None
        return ExportJobStatus(state=job.state, error=err)
