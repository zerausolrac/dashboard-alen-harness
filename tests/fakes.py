"""Test doubles: in-memory BigQuery and GCS that capture executed SQL and parameters."""
from __future__ import annotations

from dataclasses import dataclass, field
from typing import Callable

from api.core.bigquery_client import ExportJobStatus, QueryParam


@dataclass
class Call:
    label: str
    sql: str
    params: dict[str, object]


@dataclass
class FakeRunner:
    responses: dict[str, list[dict] | Callable[[dict], list[dict]]] = field(default_factory=dict)
    calls: list[Call] = field(default_factory=list)
    started: list[Call] = field(default_factory=list)
    job_state: ExportJobStatus = field(default_factory=lambda: ExportJobStatus("DONE"))
    fail_labels: set[str] = field(default_factory=set)

    def run(self, sql: str, params: list[QueryParam], *, label: str) -> list[dict]:
        p = {x.name: x.value for x in params}
        self.calls.append(Call(label, sql, p))
        if label in self.fail_labels:
            from api.core.errors import DataSourceError
            raise DataSourceError("BigQuery no disponible (fake)")
        resp = self.responses.get(label, [])
        return resp(p) if callable(resp) else [dict(r) for r in resp]

    def start(self, sql: str, params: list[QueryParam], *, label: str) -> str:
        self.started.append(Call(label, sql, {x.name: x.value for x in params}))
        return f"bqjob_{len(self.started)}"

    def wait(self, job_id: str, timeout: float) -> ExportJobStatus:
        return self.job_state

    def job_status(self, job_id: str) -> ExportJobStatus:
        return self.job_state

    def calls_for(self, label: str) -> list[Call]:
        return [c for c in self.calls if c.label == label]


@dataclass
class FakeStorage:
    def signed_urls(self, gcs_prefix: str, minutes: int) -> list[str]:
        return [f"https://storage.example/{gcs_prefix[5:]}part-000000000000.csv?sig=fake"]
