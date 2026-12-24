// Transformaciones puras para las gráficas (testeables sin DOM).
import type { DemandForecast, SalesPoint } from "@/lib/api/types";

export interface SalesChartRow {
  fecha: string;
  B2C_real: number | null;
  B2B_real: number | null;
  B2C_plan: number | null;
  B2B_plan: number | null;
}

/** Pivotea la serie por canal y separa REAL (2025-2026) de SIMULADO_PLAN (2027). */
export function pivotSales(series: SalesPoint[]): SalesChartRow[] {
  const byDate = new Map<string, SalesChartRow>();
  for (const p of series) {
    const row = byDate.get(p.fecha) ?? { fecha: p.fecha, B2C_real: null, B2B_real: null, B2C_plan: null, B2B_plan: null };
    const key = `${p.canal_distribucion}_${p.tipo_registro === "REAL" ? "real" : "plan"}` as keyof Omit<SalesChartRow, "fecha">;
    row[key] = (row[key] ?? 0) + p.venta_neta_mxn;
    byDate.set(p.fecha, row);
  }
  return [...byDate.values()].sort((a, b) => a.fecha.localeCompare(b.fecha));
}

export interface ForecastChartRow {
  fecha: string;
  real: number | null;
  pronostico: number | null;
  banda: [number, number] | null;
}

/**
 * Une histórico y pronóstico. Un valor ausente queda en null (hueco en la gráfica);
 * nunca se reemplaza por 0 (SPEC §8).
 */
export function mergeForecast(fc: DemandForecast, historyDays = 180): ForecastChartRow[] {
  const hist = fc.historico.slice(-historyDays).map<ForecastChartRow>((h) => ({
    fecha: h.fecha, real: h.valor, pronostico: null, banda: null,
  }));
  const pred = fc.pronostico.map<ForecastChartRow>((p) => ({
    fecha: p.fecha,
    real: null,
    pronostico: p.valor,
    banda: p.min_ic != null && p.max_ic != null ? [p.min_ic, p.max_ic] : null,
  }));
  return [...hist, ...pred];
}
