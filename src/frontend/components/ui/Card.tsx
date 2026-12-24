"use client";
import type { ReactNode } from "react";
import { useI18n } from "@/lib/i18n/I18nContext";

export function Card({ title, subtitle, actions, children }: { title: string; subtitle?: ReactNode; actions?: ReactNode; children: ReactNode }) {
  return (
    <section className="rounded-xl border border-line bg-surface p-5 shadow-sm">
      <header className="mb-4 flex flex-wrap items-start justify-between gap-3">
        <div>
          <h2 className="text-base font-semibold">{title}</h2>
          {subtitle && <p className="mt-0.5 text-sm text-ink-2">{subtitle}</p>}
        </div>
        {actions}
      </header>
      {children}
    </section>
  );
}

export function KpiTile({ label, value, hint }: { label: string; value: ReactNode; hint?: ReactNode }) {
  return (
    <div className="rounded-xl border border-line bg-surface p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-ink-2">{label}</p>
      <p className="mt-1 text-2xl font-semibold">{value}</p>
      {hint && <p className="mt-1 text-xs text-ink-2">{hint}</p>}
    </div>
  );
}

/** Alterna gráfica (o mapa, con `visualLabel`) y tabla. */
export function ViewToggle({ table, onChange, visualLabel }: { table: boolean; onChange: (t: boolean) => void; visualLabel?: string }) {
  const { t } = useI18n();
  return (
    <div role="group" aria-label={t.common.view} className="inline-flex rounded-md border border-line text-xs">
      <button type="button" aria-pressed={!table} onClick={() => onChange(false)} className={`px-2.5 py-1 ${!table ? "bg-brand-wash font-semibold" : ""}`}>{visualLabel ?? t.common.chart}</button>
      <button type="button" aria-pressed={table} onClick={() => onChange(true)} className={`px-2.5 py-1 ${table ? "bg-brand-wash font-semibold" : ""}`}>{t.common.table}</button>
    </div>
  );
}
