from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def inventory(tq: TenantQuery, scope: TenantScope, werks, estatus_abasto, linea_negocio) -> list[dict]:
    return tq.run("inventory", scope, [
        P("werks", "STRING", werks), P("estatus_abasto", "STRING", estatus_abasto),
        P("linea_negocio", "STRING", linea_negocio)])
