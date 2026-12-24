"use client";
import { useMemo } from "react";
import { ForecastBandChart } from "@/components/charts/ForecastBandChart";
import { ResourceView } from "@/components/states/ResourceView";
import { EmptyState } from "@/components/states/States";
import { Card } from "@/components/ui/Card";
import { StatusBadge } from "@/components/ui/StatusBadge";
import type { DemandForecast, MarketingInsights, Riesgo } from "@/lib/api/types";
import { mergeForecast } from "@/lib/charts/series";
import type { Resource } from "@/lib/hooks/useApiResource";
import { DICTIONARIES } from "@/lib/i18n/dictionaries";
import { useI18n } from "@/lib/i18n/I18nContext";

export const SKU_EN_MADURACION = DICTIONARIES.es.ai.skuMaduracion;
export const FORECAST_EMPTY = DICTIONARIES.es.ai.forecastEmpty;
export const MARKETING_EMPTY = DICTIONARIES.es.ai.marketingEmpty;
export const HORIZONTES = [30, 90, 180, 380] as const;

function ForecastContent({ data }: { data: DemandForecast }) {
  const { t } = useI18n();
  const rows = useMemo(() => mergeForecast(data), [data]);
  if (data.estado_modelo === "SKU_EN_MADURACION") {
    // Nunca se grafica un pronóstico vacío como 0 (SPEC §8): se etiqueta.
    return (
      <EmptyState message={t.ai.skuMaduracion}>
        <span className="text-xs">{t.ai.maduracionHint}</span>
      </EmptyState>
    );
  }
  return (
    <>
      <ForecastBandChart rows={rows} unidad={t.unidad[data.unidad_medida]} />
      {data.intervalos_agregados && (
        <p className="mt-2 text-xs text-ink-2">{t.ai.aggregated}</p>
      )}
    </>
  );
}

function MarketingContent({ data }: { data: MarketingInsights }) {
  const { t, fmt } = useI18n();
  const a = t.ai;
  return (
    <div className="flex flex-col gap-4">
      <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
        {data.segmentos.map((s) => (
          <div key={`${s.riesgo}-${s.subcanal}-${s.canal_distribucion}`} className="rounded-xl border border-line bg-surface p-4">
            <div className="flex items-center justify-between gap-2">
              <p className="text-sm font-semibold">{s.subcanal}</p>
              <StatusBadge status={s.riesgo} />
            </div>
            <p className="tabular mt-2 text-xs">{a.segClients(s.clientes, fmt.pct((s.churn_risk_promedio ?? 0) * 100))}</p>
            <p className="tabular text-xs text-ink-2">{a.quarterly} {fmt.mxn(s.valor_monetario_trimestral_mxn)}</p>
          </div>
        ))}
      </div>
      <div className="max-h-96 overflow-auto">
        <table className="tabular w-full text-sm">
          <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
            <tr><th className="py-1">{a.colCliente}</th><th>{a.colSubcanal}</th><th className="text-right">{a.colDias}</th><th className="text-right">{a.colValor}</th><th className="text-right">{a.colRiesgo}</th><th>{a.colNbb}</th></tr>
          </thead>
          <tbody>
            {data.clientes_accionables.map((c) => (
              <tr key={c.kunnr} className="border-t border-line">
                <td className="py-1.5">{c.name1}<span className="block text-xs text-ink-2">{c.kunnr} · {c.region}</span></td>
                <td>{c.subcanal}</td>
                <td className="text-right">{fmt.number(c.dias_ultima_compra)}</td>
                <td className="text-right">{fmt.mxn(c.valor_monetario_trimestral_mxn)}</td>
                <td className="text-right"><span className="mr-2">{c.churn_risk_score == null ? "—" : fmt.pct(c.churn_risk_score * 100)}</span><StatusBadge status={c.riesgo} /></td>
                <td className="font-medium">{c.next_best_brand ?? "—"}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}

interface Props {
  forecastData: Resource<DemandForecast>;
  marketingData: Resource<MarketingInsights>;
  canal: string;
  horizonte: number;
  onHorizonteChange: (h: number) => void;
  riesgo: Riesgo | null;
  onRiesgoChange: (r: Riesgo | null) => void;
}

/** DR-4 — Pronóstico + Marketing AI, cada uno con sus estados loading | success | empty | error. */
export function PredictiveAiStudio({ forecastData, marketingData, canal, horizonte, onHorizonteChange, riesgo, onRiesgoChange }: Props) {
  const { t } = useI18n();
  const a = t.ai;
  return (
    <div className="flex flex-col gap-6">
      <Card title={a.forecastTitle(canal)} subtitle={a.forecastSubtitle}
        actions={
          <label className="flex items-center gap-2 text-xs">
            <span className="text-ink-2">{a.horizon}</span>
            <select aria-label={a.horizonAria} value={horizonte} onChange={(e) => onHorizonteChange(Number(e.target.value))}
              className="rounded-md border border-line bg-surface px-2 py-1">
              {HORIZONTES.map((h) => <option key={h} value={h}>{h === 380 ? a.all2027 : a.nDays(h)}</option>)}
            </select>
          </label>
        }>
        <ResourceView resource={forecastData} emptyMessage={a.forecastEmpty}>{(d) => <ForecastContent data={d} />}</ResourceView>
      </Card>
      <Card title={a.mktTitle} subtitle={a.mktSubtitle}
        actions={
          <div role="group" aria-label={a.risk} className="inline-flex rounded-md border border-line text-xs">
            {([null, "ALTO", "MEDIO", "BAJO"] as const).map((r) => (
              <button key={r ?? "todos"} type="button" aria-pressed={riesgo === r} onClick={() => onRiesgoChange(r)}
                className={`px-2.5 py-1 ${riesgo === r ? "bg-brand-wash font-semibold" : ""}`}>{r ? a.riskButtons[r] : t.common.allM}</button>
            ))}
          </div>
        }>
        <ResourceView resource={marketingData} emptyMessage={a.marketingEmpty}>{(d) => <MarketingContent data={d} />}</ResourceView>
      </Card>
    </div>
  );
}
