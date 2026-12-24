from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def pairs(tq: TenantQuery, scope: TenantScope, canal: str, marca_base: str | None, min_lift: float, limit: int):
    return tq.run("cross_sell_pairs", scope, [
        P("canal", "STRING", canal), P("marca_base", "STRING", marca_base),
        P("min_lift", "FLOAT64", min_lift), P("limit", "INT64", limit)])


def opportunities(tq: TenantQuery, scope: TenantScope, canal: str, marcas_destino: list[str], limit: int):
    return tq.run("cross_sell_opportunities", scope, [
        P("canal", "STRING", canal), P("marcas_destino", "STRING", marcas_destino, array=True),
        P("limit", "INT64", limit)])
