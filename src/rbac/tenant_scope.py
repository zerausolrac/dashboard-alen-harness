"""Multi-tenant isolation by Sales Organization (vkorg).

SPEC §7: every request validates assigned vkorg before querying BigQuery.
SPEC §11 E3/E4: optional `vkorg` in request and vkorg → channel mapping.
"""
from __future__ import annotations

from dataclasses import dataclass

from rbac.roles import Role

VKORG_CANAL: dict[str, str] = {"1000": "B2C", "2000": "B2B", "3000": "B2C"}
ALL_VKORGS: frozenset[str] = frozenset(VKORG_CANAL)
CANALES = ("B2C", "B2B")


@dataclass(frozen=True)
class User:
    email: str
    role: Role
    vkorgs: frozenset[str]  # asignados; vacío para Owner (acceso total)


@dataclass(frozen=True)
class TenantScope:
    vkorgs: tuple[str, ...]

    @property
    def canales(self) -> tuple[str, ...]:
        return tuple(sorted({VKORG_CANAL[v] for v in self.vkorgs}))


class TenantAccessError(Exception):
    """Access to a vkorg/channel outside user's scope → 403."""


class InvalidTenantRequest(ValueError):
    """Non-existent vkorg/channel → 422."""


def allowed_vkorgs(user: User) -> frozenset[str]:
    if user.role is Role.OWNER:
        return ALL_VKORGS
    assigned = frozenset(user.vkorgs) & ALL_VKORGS
    if not assigned:
        raise TenantAccessError("User has no sales organizations assigned")
    if user.role is Role.VIEWER and len(assigned) != 1:
        # SPEC §9: Viewer sees "only their vkorg" (singular). Ambiguous config is rejected.
        raise TenantAccessError("A Viewer must have exactly one sales organization assigned")
    return assigned


def resolve_scope(user: User, canal: str | None = None, vkorg: str | None = None) -> TenantScope:
    """Intersection between assigned vkorgs, requested vkorg, and requested channel."""
    allowed = allowed_vkorgs(user)
    if canal in (None, "", "ALL"):
        canal = None
    elif canal not in CANALES:
        raise InvalidTenantRequest(f"Canal inválido: {canal}")

    if vkorg:
        if vkorg not in ALL_VKORGS:
            raise InvalidTenantRequest(f"Organización de ventas inválida: {vkorg}")
        if vkorg not in allowed:
            raise TenantAccessError(f"Sin acceso a la organización de ventas {vkorg}")
        candidates = {vkorg}
    else:
        candidates = set(allowed)

    if canal:
        candidates = {v for v in candidates if VKORG_CANAL[v] == canal}
        if not candidates:
            raise TenantAccessError(f"Sin acceso al canal {canal}")
    return TenantScope(vkorgs=tuple(sorted(candidates)))
