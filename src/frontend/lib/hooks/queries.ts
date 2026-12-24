"use client";
import { api } from "@/lib/api/client";
import type { CrossSell, DailySales, DeliveriesMap, DemandForecast, Inventory, MarketingInsights, Routes } from "@/lib/api/types";
import { validateFilters, type GlobalFilters } from "@/lib/filters/FilterContext";
import { useApiResource } from "./useApiResource";

/** El módulo usa el canal global; si es "Todos", los endpoints que exigen canal usan B2C. */
export const canalEspecifico = (f: GlobalFilters) => (f.canal === "ALL" ? "B2C" : f.canal);

/** Mes único del rango (YYYY-MM) o null si abarca varios meses. */
export function mesDelRango(f: GlobalFilters): string | null {
  return f.start_date.slice(0, 7) === f.end_date.slice(0, 7) ? f.start_date.slice(0, 7) : null;
}

const k = (name: string, p: object) => `${name}:${JSON.stringify(p)}`;

export function useDailySales(f: GlobalFilters) {
  const p = { canal: f.canal, marca: f.marca, region: f.region, start_date: f.start_date, end_date: f.end_date, vkorg: f.vkorg };
  return useApiResource<DailySales>(validateFilters(f) ? null : k("sales", p),
    (s) => api.get("/sales/daily", p, s), (d) => d.series.length === 0);
}

export function useCrossSell(f: GlobalFilters) {
  const p = { canal: canalEspecifico(f), marca_base: f.marca, vkorg: f.vkorg };
  return useApiResource<CrossSell>(k("cross", p), (s) => api.get("/sales/cross-sell", p, s),
    (d) => d.pairs.length === 0 && d.oportunidades.length === 0);
}

export function useInventory(f: GlobalFilters) {
  const linea = f.canal === "B2B" ? "INDUSTRIAL_B2B" : f.canal === "B2C" ? "CONSUMO_B2C" : null;
  const p = { linea_negocio: linea, vkorg: f.vkorg };
  return useApiResource<Inventory>(k("inv", p), (s) => api.get("/supply/inventory", p, s),
    (d) => d.resumen_plantas.length === 0);
}

export function useRoutes(f: GlobalFilters) {
  const p = { canal: f.canal === "ALL" ? null : f.canal, region: f.region, month: mesDelRango(f), vkorg: f.vkorg };
  return useApiResource<Routes>(k("routes", p), (s) => api.get("/logistics/routes", p, s), (d) => d.rutas.length === 0);
}

/** SPEC §12 E8 — mismos filtros que las rutas (canal, región de la planta, mes, vkorg). */
export function useDeliveriesMap(f: GlobalFilters) {
  const p = { canal: f.canal === "ALL" ? null : f.canal, region: f.region, month: mesDelRango(f), vkorg: f.vkorg };
  return useApiResource<DeliveriesMap>(k("map", p), (s) => api.get("/logistics/deliveries-map", p, s), (d) => d.flujos.length === 0);
}

export function useForecast(f: GlobalFilters, horizonte: number) {
  const p = { canal: canalEspecifico(f), marca: f.marca, horizonte_dias: horizonte, vkorg: f.vkorg };
  return useApiResource<DemandForecast>(k("fc", p), (s) => api.get("/ai/demand-forecast", p, s),
    (d) => d.historico.length === 0 && d.pronostico.length === 0);
}

export function useMarketing(f: GlobalFilters, riesgo: string | null) {
  const p = { canal: f.canal === "ALL" ? null : f.canal, riesgo, vkorg: f.vkorg };
  return useApiResource<MarketingInsights>(k("mkt", p), (s) => api.get("/ai/marketing-insights", p, s),
    (d) => d.clientes_accionables.length === 0);
}
