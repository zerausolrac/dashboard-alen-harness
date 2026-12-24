"use client";
import { useMemo } from "react";
import { DeliveriesMap as DeliveriesMapView } from "@/components/maps/DeliveriesMap";
import { ResourceView } from "@/components/states/ResourceView";
import { Card, KpiTile } from "@/components/ui/Card";
import { ExportButton } from "@/components/ui/ExportButton";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { DeliveriesMap, Inventory, InventoryItem, Routes } from "@/lib/api/types";
import type { Resource } from "@/lib/hooks/useApiResource";
import { DICTIONARIES } from "@/lib/i18n/dictionaries";
import { useI18n } from "@/lib/i18n/I18nContext";
import type { Semaforo } from "@/lib/maps/deliveries";

export const INVENTORY_EMPTY = DICTIONARIES.es.supply.invEmpty;
export const ROUTES_EMPTY = DICTIONARIES.es.supply.routesEmpty;
export const ROUTES_ERROR = DICTIONARIES.es.supply.routesError;

/** SPEC §8: alerta roja cuando dias_inventario_disponible < lead_time_dias. */
export function isRedAlert(i: InventoryItem): boolean {
  return i.estatus_abasto === "CRITICO_QUIEBRE" || (i.dias_inventario_disponible != null && i.dias_inventario_disponible < i.lead_time_dias);
}

function InventoryContent({ data }: { data: Inventory }) {
  const { t, fmt } = useI18n();
  const s = t.supply;
  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-5">
        {data.resumen_plantas.map((p) => (
          <div key={p.werks} className="rounded-xl border border-line bg-surface p-4" data-semaforo={p.semaforo}>
            <div className="flex items-start justify-between gap-2">
              <p className="text-sm font-semibold">{p.nombre_centro}</p>
              <StatusBadge status={p.semaforo} />
            </div>
            <p className="mt-1 text-xs text-ink-2">{s.skuLine(t.region[p.region] ?? p.region, p.total_skus)}</p>
            <p className="tabular mt-2 text-xs">{s.dohAvg} <b>{fmt.number(p.doh_promedio)}</b> {t.common.days}</p>
            <p className="tabular text-xs">{s.counts(p.criticos, p.bajo_reorden, p.optimos)}</p>
          </div>
        ))}
      </div>
      <Card title={s.alertsTitle} subtitle={data.fecha_corte ? s.alertsSubtitle(fmt.fecha(data.fecha_corte)) : undefined}
        actions={<ExportButton vista="abastecimiento" />}>
        {data.alertas_quiebre.length === 0 ? <p className="text-sm text-ink-2">{s.noRisks}</p> : (
          <div className="max-h-96 overflow-auto">
            <table className="tabular w-full text-sm">
              <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
                <tr><th className="py-1">{s.colPlanta}</th><th>{s.colMaterial}</th><th className="text-right">{s.colStock}</th><th className="text-right">{s.colDoh}</th><th className="text-right">{s.colLead}</th><th className="text-right">{s.colDeficit}</th><th>{s.colEstatus}</th></tr>
              </thead>
              <tbody>
                {data.alertas_quiebre.map((a) => (
                  <tr key={`${a.werks}-${a.matnr}`} data-alert={isRedAlert(a) ? "red" : undefined} className="border-t border-line">
                    <td className="py-1.5">{a.nombre_centro}</td>
                    <td>{a.maktx}<span className="block text-xs text-ink-2">{a.matnr}</span></td>
                    <td className="text-right">{fmt.number(a.stock_libre_utilizacion)} {a.unidad_medida}</td>
                    <td className="text-right font-semibold" style={{ color: isRedAlert(a) ? "var(--status-critical)" : undefined }}>{fmt.number(a.dias_inventario_disponible)}</td>
                    <td className="text-right">{a.lead_time_dias} {t.common.dayAbbr}</td>
                    <td className="text-right">{fmt.number(a.deficit_estimado)} {a.unidad_medida}</td>
                    <td><StatusBadge status={a.estatus_abasto} /></td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </Card>
    </div>
  );
}

function RoutesContent({ data }: { data: Routes }) {
  const { t, fmt } = useI18n();
  const s = t.supply;
  const k = data.kpis_otif;
  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <KpiTile label={s.otif} value={fmt.pct(k.otif_pct)} hint={s.otifHint} />
        <KpiTile label={s.embarques} value={fmt.number(k.total_embarques)} />
        <KpiTile label={s.costoFlete} value={fmt.mxn(k.costo_promedio_flete)} />
        <KpiTile label={s.ocupacion} value={fmt.pct(k.ocupacion_promedio_pct)} />
        <KpiTile label={s.incidencias} value={fmt.number(k.incidencias_count)} />
      </div>
      <Card title={s.perRoute} actions={<ExportButton vista="rutas" />}>
        <div className="max-h-96 overflow-auto">
          <table className="tabular w-full text-sm">
            <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
              <tr><th className="py-1">{s.colRuta}</th><th>{s.colCanal}</th><th>{s.colRegion}</th><th className="text-right">{s.embarques}</th><th className="text-right">{s.otif}</th><th className="text-right">{s.colCostoFlete}</th><th className="text-right">{s.colOcupacion}</th><th className="text-right">{s.incidencias}</th></tr>
            </thead>
            <tbody>
              {data.rutas.map((r) => (
                <tr key={`${r.ruta_id}-${r.canal}-${r.region}`} className="border-t border-line">
                  <td className="py-1.5 font-medium">{r.ruta_id}</td><td>{r.canal}</td><td>{t.region[r.region] ?? r.region}</td>
                  <td className="text-right">{fmt.number(r.total_embarques)}</td>
                  <td className="text-right">{fmt.pct(r.otif_pct)}</td>
                  <td className="text-right">{fmt.mxn(r.costo_flete)}</td>
                  <td className="text-right">{fmt.pct(r.ocupacion)}</td>
                  <td className="text-right">{r.incidencias}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </Card>
    </div>
  );
}

/**
 * DR-3 — Cada panel tiene su propio estado: si falla la telemetría de rutas se muestra
 * un banner con reintento sin bloquear el inventario (y viceversa).
 */
interface Props {
  inventoryData: Resource<Inventory>;
  routesData: Resource<Routes>;
  /** SPEC §12 E8. Opcional para no romper usos previos del componente. */
  mapData?: Resource<DeliveriesMap>;
}

export function SupplyAndRoutesView({ inventoryData, routesData, mapData }: Props) {
  const { t } = useI18n();
  const s = t.supply;
  // Color de cada planta en el mapa = semáforo de inventario (si el inventario ya cargó).
  const semaforos = useMemo<Record<string, Semaforo>>(
    () => Object.fromEntries((inventoryData.data?.resumen_plantas ?? []).map((p) => [p.werks, p.semaforo])),
    [inventoryData.data],
  );
  return (
    <div className="flex flex-col gap-8">
      <section aria-labelledby="inv-title" className="flex flex-col gap-3">
        <h2 id="inv-title" className="text-lg font-semibold">{s.invSection}</h2>
        <ResourceView resource={inventoryData} emptyMessage={s.invEmpty}>{(d) => <InventoryContent data={d} />}</ResourceView>
      </section>
      {mapData && (
        <section aria-labelledby="map-title" className="flex flex-col gap-3">
          <h2 id="map-title" className="text-lg font-semibold">{t.map.section}</h2>
          <DeliveriesMapView mapData={mapData} semaforos={semaforos} />
        </section>
      )}
      <section aria-labelledby="routes-title" className="flex flex-col gap-3">
        <h2 id="routes-title" className="text-lg font-semibold">{s.routesSection}</h2>
        <ResourceView resource={routesData} emptyMessage={s.routesEmpty} errorMessage={s.routesError}>{(d) => <RoutesContent data={d} />}</ResourceView>
      </section>
    </div>
  );
}
