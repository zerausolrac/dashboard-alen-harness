"use client";
import { useMemo, useState } from "react";
import { SalesTimeSeries } from "@/components/charts/SalesTimeSeries";
import { ResourceView } from "@/components/states/ResourceView";
import { Card, KpiTile, ViewToggle } from "@/components/ui/Card";
import { ExportButton } from "@/components/ui/ExportButton";
import type { DailySales } from "@/lib/api/types";
import { pivotSales } from "@/lib/charts/series";
import type { Resource } from "@/lib/hooks/useApiResource";
import { DICTIONARIES } from "@/lib/i18n/dictionaries";
import { useI18n } from "@/lib/i18n/I18nContext";

export const SALES_EMPTY = DICTIONARIES.es.sales.empty;

function SalesContent({ data }: { data: DailySales }) {
  const { t, fmt } = useI18n();
  const s = t.sales;
  const [table, setTable] = useState(false);
  const rows = useMemo(() => pivotSales(data.series), [data.series]);
  const { kpis } = data;
  const hasPlan = data.series.some((p) => p.tipo_registro === "SIMULADO_PLAN");
  return (
    <div className="flex flex-col gap-4">
      <div className="grid grid-cols-2 gap-3 lg:grid-cols-5">
        <KpiTile label={s.ventaNeta} value={fmt.mxn(kpis.venta_total)} hint={hasPlan ? s.includesPlan : s.realData} />
        <KpiTile label={s.volConsumo} value={`${fmt.number(kpis.volumen.CJ)} CJ`} hint={s.cjHint} />
        <KpiTile label={s.volIndustrial} value={`${fmt.number(kpis.volumen.TON)} TON`} hint={s.tonHint} />
        <KpiTile label={s.margen} value={fmt.pct(kpis.margen_pct)} />
        <KpiTile label={s.yoy} value={<span style={{ color: (kpis.yoy_growth ?? 0) >= 0 ? "var(--delta-up)" : "var(--status-critical)" }}>{fmt.signedPct(kpis.yoy_growth)}</span>}
          hint={kpis.yoy_growth == null ? s.noComparable : s.sameRange} />
      </div>
      <Card title={s.chartTitle} subtitle={s.chartSubtitle}
        actions={<div className="flex items-center gap-3"><ExportButton vista="venta_diaria" /><ViewToggle table={table} onChange={setTable} /></div>}>
        {table ? (
          <div className="max-h-80 overflow-auto">
            <table className="tabular w-full text-sm">
              <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
                <tr><th className="py-1">{s.colFecha}</th><th>{s.colCanal}</th><th>{s.colTipo}</th><th className="text-right">{s.ventaNeta}</th><th className="text-right">{s.colVolumen}</th></tr>
              </thead>
              <tbody>
                {data.series.map((p) => (
                  <tr key={`${p.fecha}-${p.canal_distribucion}-${p.unidad_medida}-${p.tipo_registro}`} className="border-t border-line">
                    <td className="py-1">{fmt.fecha(p.fecha)}</td><td>{p.canal_distribucion}</td>
                    <td>{p.tipo_registro === "REAL" ? s.real : s.planLabel}</td>
                    <td className="text-right">{fmt.mxn(p.venta_neta_mxn)}</td>
                    <td className="text-right">{fmt.number(p.volumen_total)} {p.unidad_medida}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        ) : <SalesTimeSeries rows={rows} />}
      </Card>
    </div>
  );
}

/** DR-1 — Estados: loading | success | empty | error (+ unauthorized). */
export function DailySalesModule({ salesData }: { salesData: Resource<DailySales> }) {
  const { t } = useI18n();
  return (
    <ResourceView resource={salesData} emptyMessage={t.sales.empty}>
      {(data) => <SalesContent data={data} />}
    </ResourceView>
  );
}
