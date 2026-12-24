"""Access audit logging → alen_app_security.auditoria_accesos."""
from __future__ import annotations

import logging
from dataclasses import asdict, dataclass, field
from datetime import datetime, timezone
from typing import Protocol

log = logging.getLogger("alen.audit")


@dataclass
class AuditEvent:
    metodo: str
    endpoint: str
    status_code: int
    resultado: str  # PERMITIDO | DENEGADO | NO_AUTENTICADO | ERROR
    email: str | None = None
    rol: str | None = None
    permiso: str | None = None
    vkorgs: list[str] = field(default_factory=list)
    ts: str = field(default_factory=lambda: datetime.now(timezone.utc).isoformat())


class AuditSink(Protocol):
    def record(self, event: AuditEvent) -> None: ...


class LoggingAuditSink:
    def record(self, event: AuditEvent) -> None:
        log.info("audit %s", asdict(event))


class InMemoryAuditSink:
    def __init__(self) -> None:
        self.events: list[AuditEvent] = []

    def record(self, event: AuditEvent) -> None:
        self.events.append(event)


class BigQueryAuditSink:
    """Streaming insert; audit failures are logged and do not fail the request."""

    def __init__(self, client, table: str = "alen_app_security.auditoria_accesos"):
        self._client = client
        self._table = f"{client.project}.{table}"

    def record(self, event: AuditEvent) -> None:
        try:
            errors = self._client.insert_rows_json(self._table, [asdict(event)])
            if errors:
                log.error("audit insert errors: %s", errors)
        except Exception:  # noqa: BLE001
            log.exception("audit sink failure")
