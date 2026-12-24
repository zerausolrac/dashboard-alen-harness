// Catálogos de dominio (SPEC §1 y docs/okf/sap_bigquery_ontology.yaml · enums).
import type { Canal } from "@/lib/api/types";

export const MARCAS: Record<"CONSUMO_B2C" | "EXPORTACION_B2C" | "INDUSTRIAL_B2B", string[]> = {
  CONSUMO_B2C: ["Cloralex", "Pinol", "Flash", "Sultán", "Cloraluz", "Microdyn", "Ensueño", "Citrex", "Blancatel"],
  EXPORTACION_B2C: ["Pinalen", "Cloralen", "Lemi Shine", "Xtra-Pine"],
  INDUSTRIAL_B2B: ["Químicos", "Resinas"],
};

export function marcasPorCanal(canal: "ALL" | Canal): string[] {
  if (canal === "B2B") return MARCAS.INDUSTRIAL_B2B;
  if (canal === "B2C") return [...MARCAS.CONSUMO_B2C, ...MARCAS.EXPORTACION_B2C];
  return [...MARCAS.CONSUMO_B2C, ...MARCAS.EXPORTACION_B2C, ...MARCAS.INDUSTRIAL_B2B];
}

export const REGIONES = ["Norte", "Occidente", "Centro", "Sureste", "Exportación"] as const;

export const CANAL_LABEL: Record<"ALL" | Canal, string> = { ALL: "Todos", B2C: "Consumo B2C", B2B: "Industrial B2B" };

export const VKORG_LABEL: Record<string, string> = {
  "1000": "1000 · México Consumo",
  "2000": "2000 · México Industrial",
  "3000": "3000 · Exportación",
};

export const FECHA_CORTE_REAL = "2026-12-16"; // REAL <= corte < SIMULADO_PLAN
export const FECHA_MIN = "2025-01-01";
export const FECHA_MAX = "2027-12-31";
