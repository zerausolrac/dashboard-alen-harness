from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from api.deps import Container, get_container, require, scope_for
from api.schemas.common import Canal, Region
from api.schemas.logistics import DeliveriesMapResponse, RoutesResponse
from api.services import logistics_service
from rbac.permissions import Permission
from rbac.tenant_scope import User

router = APIRouter(prefix="/logistics", tags=["logística"])


@router.get("/routes", response_model=RoutesResponse)
def routes(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_SUPPLY_ROUTES))],
    c: Annotated[Container, Depends(get_container)],
    canal: Canal | None = None,
    region: Region | None = None,
    month: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> RoutesResponse:
    """DR-3 — Distribution route metrics."""
    scope = scope_for(request, user, canal.value if canal else None, vkorg)
    return logistics_service.routes(c.tenant_query, scope, canal=canal.value if canal else None,
                                    region=region.value if region else None, month=month)


@router.get("/deliveries-map", response_model=DeliveriesMapResponse)
def deliveries_map(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_SUPPLY_ROUTES))],
    c: Annotated[Container, Depends(get_container)],
    canal: Canal | None = None,
    region: Region | None = None,
    month: Annotated[str | None, Query(pattern=r"^\d{4}-(0[1-9]|1[0-2])$")] = None,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> DeliveriesMapResponse:
    """DR-3 (SPEC §12 E8) — Plant → destination city deliveries for the map."""
    scope = scope_for(request, user, canal.value if canal else None, vkorg)
    return logistics_service.deliveries_map(c.tenant_query, scope, canal=canal.value if canal else None,
                                            region=region.value if region else None, month=month)
