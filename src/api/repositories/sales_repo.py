from datetime import date

from api.core.bigquery_client import QueryParam as P
from api.core.tenant_query import TenantQuery
from rbac.tenant_scope import TenantScope


def _filters(start: date, end: date, canal: str | None, marca: str | None, region: str | None) -> list[P]:
    return [P("start_date", "DATE", start), P("end_date", "DATE", end), P("canal", "STRING", canal),
            P("marca", "STRING", marca), P("region", "STRING", region)]


def daily_series(tq: TenantQuery, scope: TenantScope, start, end, canal, marca, region) -> list[dict]:
    return tq.run("sales_daily_series", scope, _filters(start, end, canal, marca, region))


def period_total(tq: TenantQuery, scope: TenantScope, start, end, canal, marca, region) -> float | None:
    rows = tq.run("sales_daily_total", scope, _filters(start, end, canal, marca, region))
    return rows[0]["venta_neta_mxn"] if rows else None
