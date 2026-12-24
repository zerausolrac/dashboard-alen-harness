"use client";
import { useEffect, useState } from "react";
import { FECHA_CORTE_REAL, FECHA_MAX, FECHA_MIN, marcasPorCanal, REGIONES } from "@/lib/catalog";
import { filterError, type GlobalFilters } from "@/lib/filters/FilterContext";
import { useI18n } from "@/lib/i18n/I18nContext";

const ANIOS = [
  { anio: "2025", start: "2025-01-01", end: "2025-12-31" },
  { anio: "2026", start: "2026-01-01", end: "2026-12-31" },
  { anio: "2027", start: "2027-01-01", end: "2027-12-31" },
];

interface Props { filters: GlobalFilters; onFilterChange: (patch: Partial<GlobalFilters>) => void }

/**
 * Filtros globales (SPEC §8). Estados: ready | validating.
 * Una fila arriba de todos los módulos; un cambio válido sincroniza todos los widgets.
 */
export function GlobalFilterBar({ filters, onFilterChange }: Props) {
  const [draft, setDraft] = useState({ start_date: filters.start_date, end_date: filters.end_date });
  useEffect(() => setDraft({ start_date: filters.start_date, end_date: filters.end_date }), [filters.start_date, filters.end_date]);

  const { t } = useI18n();
  const code = filterError({ ...filters, ...draft });
  const error = code === "incomplete" ? t.filters.errIncomplete : code === "order" ? t.filters.errOrder
    : code === "range" ? t.filters.errRange(FECHA_MIN, FECHA_MAX) : null;
  const state = error ? "validating" : "ready";
  const hint = (anio: string) => (anio === "2025" ? t.filters.historic : anio === "2026" ? t.filters.realThrough(FECHA_CORTE_REAL.slice(8)) : t.filters.plan);

  const setDate = (k: "start_date" | "end_date", v: string) => {
    const next = { ...draft, [k]: v };
    setDraft(next);
    if (!filterError({ ...filters, ...next })) onFilterChange(next); // solo se propagan rangos válidos
  };

  const marcas = marcasPorCanal(filters.canal);
  return (
    <div data-state={state} role="search" aria-label={t.filters.aria}
      className="flex flex-wrap items-end gap-4 border-b border-line bg-surface px-6 py-3 text-sm">
      <div role="group" aria-label={t.filters.year} className="flex gap-1">
        {ANIOS.map((a) => {
          const active = filters.start_date === a.start && filters.end_date === a.end;
          return (
            <button key={a.anio} type="button" aria-pressed={active} title={hint(a.anio)}
              onClick={() => onFilterChange({ start_date: a.start, end_date: a.end })}
              className={`rounded-md border border-line px-3 py-1.5 ${active ? "bg-brand-wash font-semibold text-brand" : "hover:bg-brand-wash"}`}>
              {a.anio}{a.anio === "2027" && <span className="ml-1 text-xs text-ink-2">{t.filters.planTag}</span>}
            </button>
          );
        })}
      </div>
      <label className="flex flex-col gap-1">
        <span className="text-xs text-ink-2">{t.filters.from}</span>
        <input type="date" aria-label={t.filters.startDate} min={FECHA_MIN} max={FECHA_MAX} value={draft.start_date}
          onChange={(e) => setDate("start_date", e.target.value)} className="rounded-md border border-line bg-surface px-2 py-1" />
      </label>
      <label className="flex flex-col gap-1">
        <span className="text-xs text-ink-2">{t.filters.to}</span>
        <input type="date" aria-label={t.filters.endDate} min={FECHA_MIN} max={FECHA_MAX} value={draft.end_date}
          onChange={(e) => setDate("end_date", e.target.value)} className="rounded-md border border-line bg-surface px-2 py-1" />
      </label>
      <label className="flex flex-col gap-1">
        <span className="text-xs text-ink-2">{t.filters.brand}</span>
        <select aria-label={t.filters.brandAria} value={filters.marca ?? ""} onChange={(e) => onFilterChange({ marca: e.target.value || null })}
          className="rounded-md border border-line bg-surface px-2 py-1.5">
          <option value="">{t.common.allF}</option>
          {marcas.map((m) => <option key={m} value={m}>{m}</option>)}
        </select>
      </label>
      <label className="flex flex-col gap-1">
        <span className="text-xs text-ink-2">{t.filters.region}</span>
        <select aria-label={t.filters.region} value={filters.region ?? ""} onChange={(e) => onFilterChange({ region: e.target.value || null })}
          className="rounded-md border border-line bg-surface px-2 py-1.5">
          <option value="">{t.common.allF}</option>
          {REGIONES.map((r) => <option key={r} value={r}>{t.region[r] ?? r}</option>)}
        </select>
      </label>
      {error && <p role="alert" className="pb-1.5 text-critical">{error}</p>}
    </div>
  );
}
