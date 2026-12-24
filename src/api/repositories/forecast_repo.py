from datetime import date

from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def history(tq: TenantQuery, scope: TenantScope, canal: str, marca: str | None, fecha_corte: date):
    return tq.run("forecast_history", scope, [
        P("canal", "STRING", canal), P("marca", "STRING", marca), P("fecha_corte", "DATE", fecha_corte)])


def forecast(tq: TenantQuery, scope: TenantScope, canal: str, marca: str | None, fecha_corte: date, horizonte: int):
    return tq.run("forecast_values", scope, [
        P("canal", "STRING", canal), P("marca", "STRING", marca), P("fecha_corte", "DATE", fecha_corte),
        P("horizonte_dias", "INT64", horizonte)])
