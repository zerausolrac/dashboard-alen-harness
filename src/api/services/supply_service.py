"""DR-3 — Supply: plant status indicators and stockout alerts."""
from __future__ import annotations

from collections import defaultdict
from datetime import date

from api.core.tenant_query import TenantQuery
from api.repositories import inventory_repo
from api.schemas.common import Alcance
from api.schemas.supply import InventoryItem, InventoryResponse, PlantSummary
from rbac.tenant_scope import TenantScope


def is_stockout_alert(item: InventoryItem) -> bool:
    """SPEC §8: red alert when dias_inventario_disponible < lead_time_dias."""
    if item.estatus_abasto == "CRITICO_QUIEBRE":
        return True
    return item.dias_inventario_disponible is not None and item.dias_inventario_disponible < item.lead_time_dias


def inventory(tq: TenantQuery, scope: TenantScope, *, werks: str | None, estatus_abasto: str | None,
              linea_negocio: str | None) -> InventoryResponse:
    rows = inventory_repo.inventory(tq, scope, werks, estatus_abasto, linea_negocio)
    items = [InventoryItem(**{k: v for k, v in r.items() if k in InventoryItem.model_fields}) for r in rows]

    by_plant: dict[str, list[tuple[dict, InventoryItem]]] = defaultdict(list)
    for r, it in zip(rows, items):
        by_plant[it.werks].append((r, it))

    resumen = []
    for werks_id in sorted(by_plant):
        group = by_plant[werks_id]
        first_row = group[0][0]
        estatus = {it.matnr: it.estatus_abasto for _, it in group}
        dohs = [it.dias_inventario_disponible for _, it in group if it.dias_inventario_disponible is not None]
        criticos = sum(1 for s in estatus.values() if s == "CRITICO_QUIEBRE")
        bajos = sum(1 for s in estatus.values() if s == "BAJO_REORDEN")
        resumen.append(PlantSummary(
            werks=werks_id, nombre_centro=first_row["nombre_centro"], tipo_centro=first_row["tipo_centro"],
            region=first_row["region"], total_skus=len(estatus), criticos=criticos, bajo_reorden=bajos,
            optimos=sum(1 for s in estatus.values() if s == "OPTIMO"),
            sobrestock=sum(1 for s in estatus.values() if s == "SOBRESTOCK"),
            doh_promedio=round(sum(dohs) / len(dohs), 1) if dohs else None,
            semaforo="ROJO" if criticos else ("AMARILLO" if bajos else "VERDE"),
        ))

    seen: set[tuple[str, str]] = set()
    alertas = []
    for it in sorted((i for i in items if is_stockout_alert(i)),
                     key=lambda i: (i.dias_inventario_disponible if i.dias_inventario_disponible is not None else -1)):
        if (it.werks, it.matnr) not in seen:
            seen.add((it.werks, it.matnr))
            alertas.append(it)

    fecha = max((i.fecha_corte for i in items), default=None)
    return InventoryResponse(fecha_corte=fecha if isinstance(fecha, date) else None, resumen_plantas=resumen,
                             alertas_quiebre=alertas, alcance=Alcance(vkorgs=list(scope.vkorgs)))
