from typing import Annotated

from fastapi import APIRouter, Depends, Path, Request

from api.deps import Container, get_container, require, scope_for
from api.schemas.exports import ExportRequest, ExportResponse, VistaExport
from api.services import export_service
from rbac.permissions import Permission
from rbac.policy import authorize
from rbac.tenant_scope import User

router = APIRouter(prefix="/exports", tags=["exports"])

# Defense-in-depth: in addition to EXPORT_DATA, the user must be permitted to view the underlying view.
PERMISO_VISTA = {
    VistaExport.venta_diaria: Permission.VIEW_SALES,
    VistaExport.cross_sell: Permission.VIEW_CROSS_SELL_AI,
    VistaExport.abastecimiento: Permission.VIEW_SUPPLY_ROUTES,
    VistaExport.rutas: Permission.VIEW_SUPPLY_ROUTES,
}


@router.post("", response_model=ExportResponse)
def create_export(
    request: Request,
    body: ExportRequest,
    user: Annotated[User, Depends(require(Permission.EXPORT_DATA))],
    c: Annotated[Container, Depends(get_container)],
) -> ExportResponse:
    """DR-5 — Export filtered view to CSV (asynchronous if exceeding 50,000 rows)."""
    authorize(user, PERMISO_VISTA[body.vista])
    canal = None if body.filtros.canal.value == "ALL" else body.filtros.canal.value
    scope = scope_for(request, user, canal, body.filtros.vkorg)
    return export_service.create_export(c.tenant_query, c.runner, c.storage, c.settings, user, scope, body)


@router.get("/{job_id}", response_model=ExportResponse)
def get_export(
    user: Annotated[User, Depends(require(Permission.EXPORT_DATA))],
    c: Annotated[Container, Depends(get_container)],
    job_id: Annotated[str, Path(pattern=r"^[0-9a-f]{32}$")],
) -> ExportResponse:
    """SPEC §11 E2 — Export status (creator only)."""
    return export_service.get_export(c.runner, c.storage, c.settings, user, job_id)
