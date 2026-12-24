"""DR-2 — Cross-Sell (affinity) and opportunities."""
from __future__ import annotations

from api.core.tenant_query import TenantQuery
from api.repositories import cross_sell_repo
from api.schemas.common import Alcance
from api.schemas.sales import CrossSellOpportunity, CrossSellPair, CrossSellResponse
from rbac.tenant_scope import TenantScope

PAIRS_LIMIT = 50
FALLBACK_LIMIT = 10
OPPORTUNITIES_LIMIT = 25


def _pair(r: dict) -> CrossSellPair:
    return CrossSellPair(
        vkorg=r["vkorg"], producto_a=r["producto_a"], producto_a_desc=r["producto_a_desc"], marca_a=r["marca_a"],
        producto_b=r["producto_b"], producto_b_desc=r["producto_b_desc"], marca_b=r["marca_b"],
        frecuencia=r["frecuencia_conjunta"], soporte=r["soporte_pct"], confianza=r["confianza_pct"], lift=r["lift"])


def cross_sell(tq: TenantQuery, scope: TenantScope, *, canal: str, marca_base: str | None,
               min_lift: float) -> CrossSellResponse:
    rows = cross_sell_repo.pairs(tq, scope, canal, marca_base, min_lift, PAIRS_LIMIT)
    fallback = mensaje = None
    if marca_base and not rows:
        # DR-2: insufficient history -> suggest top combinations for the segment (B2C/B2B).
        rows = cross_sell_repo.pairs(tq, scope, canal, None, min_lift, FALLBACK_LIMIT)
        fallback = "TOP_SEGMENTO"
        mensaje = (f"{marca_base} does not have sufficient history in {canal}; "
                   f"showing top combinations for the {canal} segment.")

    destinos = sorted({r["marca_b"] for r in rows}) if marca_base and not fallback else []
    opps = cross_sell_repo.opportunities(tq, scope, canal, destinos, OPPORTUNITIES_LIMIT)
    return CrossSellResponse(
        pairs=[_pair(r) for r in rows],
        oportunidades=[CrossSellOpportunity(**o) for o in opps],
        fallback=fallback,
        mensaje=mensaje,
        alcance=Alcance(vkorgs=list(scope.vkorgs)),
    )
