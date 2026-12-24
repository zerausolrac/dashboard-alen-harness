"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { CanalFiltro } from "@/lib/api/types";
import { FECHA_MAX, FECHA_MIN } from "@/lib/catalog";

export interface GlobalFilters {
  canal: CanalFiltro;
  start_date: string;
  end_date: string;
  marca: string | null;
  region: string | null;
  vkorg: string | null; // activeVkorg (SPEC §8, §11 E3)
}

export const DEFAULT_FILTERS: GlobalFilters = {
  canal: "ALL", start_date: "2026-01-01", end_date: "2026-12-31", marca: null, region: null, vkorg: null,
};

export type FilterError = "incomplete" | "order" | "range";

/** Código de error del rango de fechas (el texto lo pone la interfaz según el idioma). */
export function filterError(f: GlobalFilters): FilterError | null {
  if (!f.start_date || !f.end_date) return "incomplete";
  if (f.start_date > f.end_date) return "order";
  if (f.start_date < FECHA_MIN || f.end_date > FECHA_MAX) return "range";
  return null;
}

/** Mensaje en español (o null si el rango es válido). */
export function validateFilters(f: GlobalFilters): string | null {
  const e = filterError(f);
  if (e === "incomplete") return "Selecciona un rango de fechas completo";
  if (e === "order") return "La fecha inicial debe ser anterior a la final";
  if (e === "range") return `El rango debe estar entre ${FECHA_MIN} y ${FECHA_MAX}`;
  return null;
}

interface Ctx {
  filters: GlobalFilters;
  setFilters: (patch: Partial<GlobalFilters>) => void;
}

const FilterContext = createContext<Ctx | null>(null);

function fromUrl(): Partial<GlobalFilters> {
  if (typeof window === "undefined") return {};
  const q = new URLSearchParams(window.location.search);
  const out: Partial<GlobalFilters> = {};
  const canal = q.get("canal");
  if (canal === "ALL" || canal === "B2C" || canal === "B2B") out.canal = canal;
  for (const k of ["start_date", "end_date"] as const) {
    const v = q.get(k);
    if (v && /^\d{4}-\d{2}-\d{2}$/.test(v)) out[k] = v;
  }
  for (const k of ["marca", "region", "vkorg"] as const) {
    const v = q.get(k);
    if (v) out[k] = v;
  }
  return out;
}

function toUrl(f: GlobalFilters) {
  if (typeof window === "undefined") return;
  const q = new URLSearchParams();
  for (const [k, v] of Object.entries(f)) if (v) q.set(k, String(v));
  window.history.replaceState(null, "", `${window.location.pathname}?${q.toString()}`);
}

export function FilterProvider({ children, initial }: { children: ReactNode; initial?: Partial<GlobalFilters> }) {
  const [filters, set] = useState<GlobalFilters>(() => ({ ...DEFAULT_FILTERS, ...initial }));
  // La URL se lee solo en el cliente, después de montar, para no desajustar la hidratación SSR.
  useEffect(() => {
    const fromQuery = fromUrl();
    if (Object.keys(fromQuery).length) set((prev) => ({ ...prev, ...fromQuery }));
  }, []);
  // Filtros persistentes y compartibles por URL. Se escribe en un efecto (después del render) y no dentro
  // del updater de set(): Next.js intercepta history.replaceState y actualiza su Router, y hacerlo durante
  // el render de FilterProvider dispara "Cannot update a component (Router) while rendering…".
  // Solo tras un cambio del usuario (dirty), para no reescribir la URL al montar.
  const dirty = useRef(false);
  useEffect(() => {
    if (dirty.current) toUrl(filters);
  }, [filters]);
  const setFilters = useCallback((patch: Partial<GlobalFilters>) => {
    dirty.current = true;
    set((prev) => ({ ...prev, ...patch }));
  }, []);
  const value = useMemo(() => ({ filters, setFilters }), [filters, setFilters]);
  return <FilterContext.Provider value={value}>{children}</FilterContext.Provider>;
}

export function useFilters(): Ctx {
  const ctx = useContext(FilterContext);
  if (!ctx) throw new Error("useFilters requiere <FilterProvider>");
  return ctx;
}
