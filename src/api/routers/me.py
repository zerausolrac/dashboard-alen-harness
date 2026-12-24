from typing import Annotated

from fastapi import APIRouter, Depends

from api.deps import current_user
from api.schemas.me import MeResponse
from rbac.permissions import permissions_for
from rbac.tenant_scope import TenantAccessError, User, allowed_vkorgs

router = APIRouter(tags=["sesión"])


@router.get("/me", response_model=MeResponse)
def me(user: Annotated[User, Depends(current_user)]) -> MeResponse:
    """SPEC §11 E1 — User session for AlEnDashboardShell."""
    try:
        vkorgs = sorted(allowed_vkorgs(user))
    except TenantAccessError:
        vkorgs = []
    return MeResponse(email=user.email, rol=user.role.value, vkorgs_asignados=vkorgs,
                      permisos=permissions_for(user.role) if vkorgs else [])
