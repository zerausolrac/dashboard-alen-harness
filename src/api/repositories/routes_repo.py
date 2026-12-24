from datetime import date

from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def routes(tq: TenantQuery, scope: TenantScope, canal: str | None, region: str | None, mes: date | None):
    return tq.run("routes", scope, [
        P("canal", "STRING", canal), P("region", "STRING", region), P("mes", "DATE", mes)])


def deliveries_map(tq: TenantQuery, scope: TenantScope, canal: str | None, region: str | None, mes: date | None):
    return tq.run("deliveries_map", scope, [
        P("canal", "STRING", canal), P("region", "STRING", region), P("mes", "DATE", mes)])
