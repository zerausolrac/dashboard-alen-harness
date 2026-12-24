from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from api.deps import Container, get_container, require, scope_for
from api.schemas.ai import DemandForecastResponse, MarketingInsightsResponse
from api.schemas.common import Canal, Riesgo
from api.services import forecast_service, marketing_service
from rbac.permissions import Permission
from rbac.tenant_scope import User

router = APIRouter(prefix="/ai", tags=["ai predictiva"])


@router.get("/demand-forecast", response_model=DemandForecastResponse)
def demand_forecast(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_FORECAST))],
    c: Annotated[Container, Depends(get_container)],
    canal: Canal,
    marca: Annotated[str | None, Query(max_length=60)] = None,
    horizonte_dias: Annotated[int, Query(ge=1)] = 90,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> DemandForecastResponse:
    """DR-4 — ARIMA+ forecast (historical 2025-2026 + 2027 horizon)."""
    scope = scope_for(request, user, canal.value, vkorg)
    return forecast_service.demand_forecast(c.tenant_query, c.settings, scope, canal=canal.value, marca=marca,
                                            horizonte_dias=horizonte_dias)


@router.get("/marketing-insights", response_model=MarketingInsightsResponse)
def marketing_insights(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_CROSS_SELL_AI))],
    c: Annotated[Container, Depends(get_container)],
    canal: Canal | None = None,
    riesgo: Riesgo | None = None,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> MarketingInsightsResponse:
    """DR-4 — RFM segmentation, churn, and Next Best Offer."""
    scope = scope_for(request, user, canal.value if canal else None, vkorg)
    return marketing_service.marketing_insights(c.tenant_query, scope, canal=canal.value if canal else None,
                                                riesgo=riesgo.value if riesgo else None)
