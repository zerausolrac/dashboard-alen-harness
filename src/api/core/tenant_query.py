"""Multi-tenant guard (CLAUDE.md §2): no query executes without filtering by vkorg."""
from __future__ import annotations

from functools import lru_cache
from pathlib import Path

from api.core.bigquery_client import QueryParam, QueryRunner
from rbac.tenant_scope import TenantScope

SQL_DIR = Path(__file__).resolve().parent.parent / "sql"
TENANT_PREDICATE = "vkorg IN UNNEST(@vkorgs)"


class TenantGuardError(RuntimeError):
    """Programming error: a query fails to apply the multi-tenant filter."""


@lru_cache(maxsize=None)
def load_sql(name: str) -> str:
    sql = (SQL_DIR / f"{name}.sql").read_text(encoding="utf-8")
    if TENANT_PREDICATE not in sql:
        raise TenantGuardError(f"{name}.sql does not contain the mandatory predicate '{TENANT_PREDICATE}'")
    return sql


class TenantQuery:
    def __init__(self, runner: QueryRunner):
        self.runner = runner

    def _params(self, scope: TenantScope, params: list[QueryParam]) -> list[QueryParam]:
        if not scope.vkorgs:
            raise TenantGuardError("TenantScope vacío")
        if any(p.name == "vkorgs" for p in params):
            raise TenantGuardError("El parámetro @vkorgs lo inyecta solo TenantQuery")
        return [*params, QueryParam("vkorgs", "STRING", list(scope.vkorgs), array=True)]

    def run(self, name: str, scope: TenantScope, params: list[QueryParam] | None = None) -> list[dict]:
        return self.runner.run(load_sql(name), self._params(scope, params or []), label=name)

    def sql_and_params(self, name: str, scope: TenantScope, params: list[QueryParam]) -> tuple[str, list[QueryParam]]:
        return load_sql(name), self._params(scope, params)
