"""DR-4 — ARIMA_PLUS demand forecasting."""
from __future__ import annotations

from api.config import Settings
from api.core.errors import BadRequestError
from api.core.tenant_query import TenantQuery
from api.repositories import forecast_repo
from api.schemas.ai import SKU_EN_MADURACION, DemandForecastResponse, ForecastPoint, HistoricoPoint
from api.schemas.common import Alcance
from rbac.tenant_scope import TenantScope

UNIDAD_POR_CANAL = {"B2C": "CJ", "B2B": "TON"}


def _num(v):
    return None if v is None else round(float(v), 2)


def demand_forecast(tq: TenantQuery, settings: Settings, scope: TenantScope, *, canal: str, marca: str | None,
                    horizonte_dias: int) -> DemandForecastResponse:
    if not 1 <= horizonte_dias <= settings.forecast_max_horizon:
        raise BadRequestError(f"horizonte_dias must be between 1 and {settings.forecast_max_horizon}")

    hist = forecast_repo.history(tq, scope, canal, marca, settings.fecha_corte_real)
    fc = forecast_repo.forecast(tq, scope, canal, marca, settings.fecha_corte_real, horizonte_dias)

    # SPEC §8: an empty forecast is never plotted as 0; nulls are preserved.
    pronostico = [ForecastPoint(
        fecha=r["fecha"], valor=_num(r["forecast_value"]),
        min_ic=None if r["prediction_interval_lower_bound"] is None else max(0.0, _num(r["prediction_interval_lower_bound"])),
        max_ic=_num(r["prediction_interval_upper_bound"]),
    ) for r in fc]
    sin_modelo = not pronostico or all(p.valor is None for p in pronostico)

    return DemandForecastResponse(
        historico=[HistoricoPoint(fecha=r["fecha"], valor=_num(r["volumen_total"]))
                   for r in hist if r["volumen_total"] is not None],
        pronostico=[] if sin_modelo else pronostico,
        estado_modelo="SKU_EN_MADURACION" if sin_modelo else "OK",
        mensaje=SKU_EN_MADURACION if sin_modelo else None,
        unidad_medida=UNIDAD_POR_CANAL[canal],
        intervalos_agregados=any((r.get("series") or 0) > 1 for r in fc),
        alcance=Alcance(vkorgs=list(scope.vkorgs)),
    )
