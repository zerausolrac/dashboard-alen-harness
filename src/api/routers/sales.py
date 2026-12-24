from datetime import date
from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from api.deps import Container, get_container, require, scope_for
from api.schemas.common import Canal, CanalFiltro, Region
from api.schemas.sales import CrossSellResponse, DailySalesResponse
from api.services import cross_sell_service, sales_service
from rbac.permissions import Permission
from rbac.tenant_scope import User

router = APIRouter(prefix="/sales", tags=["comercial"])


@router.get("/daily", response_model=DailySalesResponse)
def daily(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_SALES))],
    c: Annotated[Container, Depends(get_container)],
    canal: CanalFiltro = CanalFiltro.ALL,
    marca: Annotated[str | None, Query(max_length=60)] = None,
    start_date: date = date(2026, 1, 1),
    end_date: date = date(2026, 12, 16),
    region: Region | None = None,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> DailySalesResponse:
    """DR-1 — Daily sales KPIs and time series."""
    scope = scope_for(request, user, canal.value, vkorg)
    return sales_service.daily_sales(
        c.tenant_query, c.settings, scope, canal=None if canal is CanalFiltro.ALL else canal.value,
        marca=marca, region=region.value if region else None, start=start_date, end=end_date)


@router.get("/cross-sell", response_model=CrossSellResponse)
def cross_sell(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_CROSS_SELL_AI))],
    c: Annotated[Container, Depends(get_container)],
    canal: Canal,
    marca_base: Annotated[str | None, Query(max_length=60)] = None,
    min_lift: Annotated[float, Query(ge=1.0, le=100.0)] = 1.2,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> CrossSellResponse:
    """DR-2 — Affinity matrix and recommendations."""
    scope = scope_for(request, user, canal.value, vkorg)
    return cross_sell_service.cross_sell(c.tenant_query, scope, canal=canal.value, marca_base=marca_base,
                                         min_lift=min_lift)
