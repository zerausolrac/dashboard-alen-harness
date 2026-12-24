"""Permissions matrix. Literal copy of SPEC §9; do not add permissions outside the SPEC."""
from enum import Enum
from types import MappingProxyType

from rbac.roles import Role


class Permission(str, Enum):
    VIEW_SALES = "VIEW_SALES"                  # Ver Venta Diaria (B2C y B2B)
    VIEW_CROSS_SELL_AI = "VIEW_CROSS_SELL_AI"  # Ver Cross-Sell y Marketing AI
    VIEW_SUPPLY_ROUTES = "VIEW_SUPPLY_ROUTES"  # Ver Abastecimiento y Rutas
    VIEW_FORECAST = "VIEW_FORECAST"            # Ejecutar / Ver Pronóstico Demanda 2027
    EXPORT_DATA = "EXPORT_DATA"                # Exportar Datasets (CSV)


_P = Permission
ROLE_PERMISSIONS = MappingProxyType({
    Role.OWNER: frozenset({_P.VIEW_SALES, _P.VIEW_CROSS_SELL_AI, _P.VIEW_SUPPLY_ROUTES, _P.VIEW_FORECAST, _P.EXPORT_DATA}),
    Role.ADMIN: frozenset({_P.VIEW_SALES, _P.VIEW_CROSS_SELL_AI, _P.VIEW_SUPPLY_ROUTES, _P.VIEW_FORECAST, _P.EXPORT_DATA}),
    Role.ANALYST: frozenset({_P.VIEW_SALES, _P.VIEW_CROSS_SELL_AI, _P.VIEW_SUPPLY_ROUTES, _P.VIEW_FORECAST}),
    # Viewer: sales only for their vkorg, and supply/routes in read-only (tenant_scope limits to their vkorg).
    Role.VIEWER: frozenset({_P.VIEW_SALES, _P.VIEW_SUPPLY_ROUTES}),
})


def has_permission(role: Role, permission: Permission) -> bool:
    return permission in ROLE_PERMISSIONS.get(role, frozenset())


def permissions_for(role: Role) -> list[str]:
    return sorted(p.value for p in ROLE_PERMISSIONS.get(role, frozenset()))
