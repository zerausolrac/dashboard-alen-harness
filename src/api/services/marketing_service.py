"""DR-4 — Marketing AI: RFM segmentation, churn, and Next Best Offer."""
from __future__ import annotations

from api.core.tenant_query import TenantQuery
from api.repositories import marketing_repo
from api.schemas.ai import ClienteAccionable, MarketingInsightsResponse, Segmento
from api.schemas.common import Alcance
from rbac.tenant_scope import TenantScope

CLIENTS_LIMIT = 50


def marketing_insights(tq: TenantQuery, scope: TenantScope, *, canal: str | None,
                       riesgo: str | None) -> MarketingInsightsResponse:
    segs = marketing_repo.segments(tq, scope, canal, riesgo)
    clients = marketing_repo.clients(tq, scope, canal, riesgo, CLIENTS_LIMIT)
    return MarketingInsightsResponse(
        segmentos=[Segmento(**{**s, "churn_risk_promedio": None if s["churn_risk_promedio"] is None
                               else round(s["churn_risk_promedio"], 4)}) for s in segs],
        clientes_accionables=[ClienteAccionable(**c) for c in clients],
        alcance=Alcance(vkorgs=list(scope.vkorgs)),
    )
