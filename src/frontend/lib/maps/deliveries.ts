// Modelo puro del mapa de entregas (SPEC §12 E8). Sin dependencias de Google Maps: testeable en jsdom.
import type { DeliveriesMap, DeliveryFlow, Inventory, MapPlant } from "@/lib/api/types";

export type OtifBand = "good" | "warning" | "critical" | "none";
export type Semaforo = Inventory["resumen_plantas"][number]["semaforo"];

/** OTIF ≥ 90 % verde, 80–90 % ámbar, < 80 % rojo; sin entregas cerradas = sin color (nunca 0 %). */
export function otifBand(otif: number | null): OtifBand {
  if (otif == null) return "none";
  if (otif >= 90) return "good";
  if (otif >= 80) return "warning";
  return "critical";
}

export const OTIF_COLOR_VAR: Record<OtifBand, string> = {
  good: "--status-good", warning: "--status-warning", critical: "--status-critical", none: "--text-secondary",
};
export const SEMAFORO_COLOR_VAR: Record<Semaforo | "NONE", string> = {
  VERDE: "--status-good", AMARILLO: "--status-warning", ROJO: "--status-critical", NONE: "--text-secondary",
};

/** Escala por raíz cuadrada (el área/grosor percibido crece con el valor sin que los grandes tapen a los chicos). */
export function sqrtScale(value: number, max: number, outMin: number, outMax: number): number {
  if (max <= 0 || value <= 0) return outMin;
  return outMin + (outMax - outMin) * Math.sqrt(Math.min(value, max) / max);
}

export interface CityPoint {
  ciudad: string;
  pais: string;
  region_destino: string;
  latitud: number;
  longitud: number;
  total_embarques: number;
  en_ruta: number;
  incidencias: number;
  size: number;
}

export interface PlantPoint extends MapPlant {
  semaforo: Semaforo | "NONE";
}

export interface FlowLine {
  flow: DeliveryFlow;
  plant: MapPlant;
  band: OtifBand;
  weight: number;
}

export interface MapModel {
  plants: PlantPoint[];
  cities: CityPoint[];
  lines: FlowLine[];
}

/** Una ciudad puede recibir de varias plantas: se agrega para dibujar un solo punto por destino. */
export function aggregateCities(flujos: DeliveryFlow[]): Omit<CityPoint, "size">[] {
  const byCity = new Map<string, Omit<CityPoint, "size">>();
  for (const f of flujos) {
    const c = byCity.get(f.ciudad) ?? {
      ciudad: f.ciudad, pais: f.pais, region_destino: f.region_destino, latitud: f.latitud, longitud: f.longitud,
      total_embarques: 0, en_ruta: 0, incidencias: 0,
    };
    c.total_embarques += f.total_embarques;
    c.en_ruta += f.en_ruta;
    c.incidencias += f.incidencias;
    byCity.set(f.ciudad, c);
  }
  return [...byCity.values()];
}

export function buildMapModel(data: DeliveriesMap, semaforos: Record<string, Semaforo>): MapModel {
  const plantsByWerks = new Map(data.plantas.map((p) => [p.werks, p]));
  const cities = aggregateCities(data.flujos);
  const maxCity = Math.max(0, ...cities.map((c) => c.total_embarques));
  const maxFlow = Math.max(0, ...data.flujos.map((f) => f.total_embarques));
  return {
    plants: data.plantas.map((p) => ({ ...p, semaforo: semaforos[p.werks] ?? "NONE" })),
    cities: cities.map((c) => ({ ...c, size: Math.round(sqrtScale(c.total_embarques, maxCity, 10, 30)) })),
    lines: data.flujos
      .filter((f) => plantsByWerks.has(f.werks_origen))
      .map((f) => ({
        flow: f, plant: plantsByWerks.get(f.werks_origen)!, band: otifBand(f.otif_pct),
        weight: Math.round(sqrtScale(f.total_embarques, maxFlow, 2, 10) * 10) / 10,
      })),
  };
}
