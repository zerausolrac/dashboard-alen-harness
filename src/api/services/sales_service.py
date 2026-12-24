"""DR-1 — B2C/B2B daily sales."""
from __future__ import annotations

from datetime import date

from api.config import Settings
from api.core.errors import BadRequestError
from api.core.tenant_query import TenantQuery
from api.repositories import sales_repo
from api.schemas.common import Alcance
from api.schemas.sales import DailySalesResponse, SalesKpis, SalesPoint, Volumen
from rbac.tenant_scope import TenantScope


def _minus_year(d: date) -> date:
    try:
        return d.replace(year=d.year - 1)
    except ValueError:  # 29-feb
        return d.replace(year=d.year - 1, day=28)


def validate_range(settings: Settings, start: date, end: date) -> None:
    if start > end:
        raise BadRequestError("start_date debe ser menor o igual a end_date")
    if start < settings.fecha_min or end > settings.fecha_max:
        raise BadRequestError(f"El rango debe estar entre {settings.fecha_min} y {settings.fecha_max}")


def daily_sales(tq: TenantQuery, settings: Settings, scope: TenantScope, *, canal: str | None, marca: str | None,
                region: str | None, start: date, end: date) -> DailySalesResponse:
    validate_range(settings, start, end)
    rows = sales_repo.daily_series(tq, scope, start, end, canal, marca, region)

    venta = sum(r["venta_neta_mxn"] or 0 for r in rows)
    margen = sum(r["margen_bruto_mxn"] or 0 for r in rows)
    volumen = Volumen()
    for r in rows:  # A11: nunca se suman CJ con TON
        if r["unidad_medida"] == "CJ":
            volumen.CJ += r["volumen_total"] or 0
        elif r["unidad_medida"] == "TON":
            volumen.TON += r["volumen_total"] or 0
    volumen = Volumen(CJ=round(volumen.CJ, 2), TON=round(volumen.TON, 2))

    yoy = None
    prev_start, prev_end = _minus_year(start), _minus_year(end)
    if rows and prev_start >= settings.fecha_min:
        prev = sales_repo.period_total(tq, scope, prev_start, prev_end, canal, marca, region)
        if prev:
            yoy = round((venta - prev) / prev * 100, 2)

    return DailySalesResponse(
        kpis=SalesKpis(
            venta_total=round(venta, 2),
            volumen=volumen,
            margen_pct=round(margen / venta * 100, 2) if venta else None,
            yoy_growth=yoy,
        ),
        series=[SalesPoint(**r) for r in rows],
        alcance=Alcance(vkorgs=list(scope.vkorgs)),
    )
