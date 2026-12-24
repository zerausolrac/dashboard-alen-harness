from typing import Annotated

from fastapi import APIRouter, Depends, Query, Request

from api.deps import Container, get_container, require, scope_for
from api.schemas.common import EstatusAbasto, LineaNegocio
from api.schemas.supply import InventoryResponse
from api.services import supply_service
from rbac.permissions import Permission
from rbac.tenant_scope import User

router = APIRouter(prefix="/supply", tags=["abastecimiento"])

CANAL_POR_LINEA = {LineaNegocio.CONSUMO_B2C: "B2C", LineaNegocio.INDUSTRIAL_B2B: "B2B"}


@router.get("/inventory", response_model=InventoryResponse)
def inventory(
    request: Request,
    user: Annotated[User, Depends(require(Permission.VIEW_SUPPLY_ROUTES))],
    c: Annotated[Container, Depends(get_container)],
    werks: Annotated[str | None, Query(max_length=40)] = None,
    estatus_abasto: EstatusAbasto | None = None,
    linea_negocio: LineaNegocio | None = None,
    vkorg: Annotated[str | None, Query(max_length=4)] = None,
) -> InventoryResponse:
    """DR-3 — Inventory supply status by plant/DC."""
    canal = CANAL_POR_LINEA.get(linea_negocio) if linea_negocio else None
    scope = scope_for(request, user, canal, vkorg)
    return supply_service.inventory(
        c.tenant_query, scope, werks=werks, estatus_abasto=estatus_abasto.value if estatus_abasto else None,
        linea_negocio=linea_negocio.value if linea_negocio else None)
