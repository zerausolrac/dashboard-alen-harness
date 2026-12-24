from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def segments(tq: TenantQuery, scope: TenantScope, canal: str | None, riesgo: str | None):
    return tq.run("marketing_segments", scope, [P("canal", "STRING", canal), P("riesgo", "STRING", riesgo)])


def clients(tq: TenantQuery, scope: TenantScope, canal: str | None, riesgo: str | None, limit: int):
    return tq.run("marketing_clients", scope, [
        P("canal", "STRING", canal), P("riesgo", "STRING", riesgo), P("limit", "INT64", limit)])
