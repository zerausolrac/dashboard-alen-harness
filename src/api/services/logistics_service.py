"""DR-3 — Route performance (weighted OTIF)."""
from __future__ import annotations

from datetime import date

from api.core.tenant_query import TenantQuery
from api.repositories import routes_repo
from api.schemas.common import Alcance
from api.schemas.logistics import (DeliveriesMapResponse, DeliveryFlow, MapPlant, OtifKpis, RouteMetrics,
                                   RoutesResponse)
from rbac.tenant_scope import TenantScope


def _ratio(num: float, den: float, scale: float = 1.0) -> float | None:
    return round(num / den * scale, 2) if den else None


def routes(tq: TenantQuery, scope: TenantScope, *, canal: str | None, region: str | None,
           month: str | None) -> RoutesResponse:
    mes = date.fromisoformat(f"{month}-01") if month else None
    rows = routes_repo.routes(tq, scope, canal, region, mes)
    rutas = [RouteMetrics(
        ruta_id=r["ruta_id"], canal=r["canal"], region=r["region"], total_embarques=int(r["total_embarques"] or 0),
        otif_pct=_ratio(r["embarques_a_tiempo"] or 0, r["embarques_cerrados"] or 0, 100),
        costo_flete=_ratio(r["costo_total_flete_mxn"] or 0, r["total_embarques"] or 0),
        ocupacion=_ratio(r["ocupacion_ponderada"] or 0, r["total_embarques"] or 0),
        incidencias=int(r["incidencias_count"] or 0),
    ) for r in rows]

    tot = lambda k: sum((r[k] or 0) for r in rows)  # noqa: E731
    kpis = OtifKpis(
        otif_pct=_ratio(tot("embarques_a_tiempo"), tot("embarques_cerrados"), 100),
        total_embarques=int(tot("total_embarques")),
        costo_promedio_flete=_ratio(tot("costo_total_flete_mxn"), tot("total_embarques")),
        ocupacion_promedio_pct=_ratio(tot("ocupacion_ponderada"), tot("total_embarques")),
        incidencias_count=int(tot("incidencias_count")),
    )
    return RoutesResponse(kpis_otif=kpis, rutas=rutas, alcance=Alcance(vkorgs=list(scope.vkorgs)))


def deliveries_map(tq: TenantQuery, scope: TenantScope, *, canal: str | None, region: str | None,
                   month: str | None) -> DeliveriesMapResponse:
    """SPEC §12 E8 — plant → destination city flows and origin plants with total shipments."""
    mes = date.fromisoformat(f"{month}-01") if month else None
    rows = routes_repo.deliveries_map(tq, scope, canal, region, mes)
    flujos = [DeliveryFlow(
        werks_origen=r["werks_origen"], ciudad=r["ciudad"], region_destino=r["region_destino"], pais=r["pais"],
        latitud=float(r["latitud_destino"]), longitud=float(r["longitud_destino"]),
        total_embarques=int(r["total_embarques"] or 0),
        otif_pct=_ratio(r["embarques_a_tiempo"] or 0, r["embarques_cerrados"] or 0, 100),
        en_ruta=int(r["en_ruta"] or 0), incidencias=int(r["incidencias_count"] or 0),
        costo_promedio_flete=_ratio(r["costo_total_flete_mxn"] or 0, r["total_embarques"] or 0),
    ) for r in rows]

    plantas: dict[str, MapPlant] = {}
    for r in rows:
        p = plantas.get(r["werks_origen"])
        if p is None:
            p = plantas[r["werks_origen"]] = MapPlant(
                werks=r["werks_origen"], nombre_centro=r["nombre_centro"], tipo_centro=r["tipo_centro"],
                latitud=float(r["latitud_origen"]), longitud=float(r["longitud_origen"]), total_embarques=0)
        p.total_embarques += int(r["total_embarques"] or 0)
    return DeliveriesMapResponse(plantas=list(plantas.values()), flujos=flujos,
                                 alcance=Alcance(vkorgs=list(scope.vkorgs)))
