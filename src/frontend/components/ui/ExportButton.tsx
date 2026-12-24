"use client";
import { useEffect, useState } from "react";
import { api, ApiError } from "@/lib/api/client";
import type { ExportJob, VistaExport } from "@/lib/api/types";
import { useFilters } from "@/lib/filters/FilterContext";
import { errorText, useI18n } from "@/lib/i18n/I18nContext";
import { can, useSession } from "@/lib/session/SessionContext";

const POLL_MS = 5000;

/** DR-5: exporta la vista con los filtros activos. Solo visible con EXPORT_DATA (la API lo valida). */
export function ExportButton({ vista, extra = {} }: { vista: VistaExport; extra?: Record<string, string | null> }) {
  const { data: me } = useSession();
  const { filters } = useFilters();
  const i18n = useI18n();
  const { t, fmt } = i18n;
  const [job, setJob] = useState<ExportJob | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    if (!job || (job.status !== "queued" && job.status !== "running")) return;
    const timer = setTimeout(async () => {
      try {
        setJob(await api.get<ExportJob>(`/exports/${job.job_id}`));
      } catch (e) {
        setError(e instanceof ApiError ? errorText(i18n, e.code, e.message) : t.export.pollError);
      }
    }, POLL_MS);
    return () => clearTimeout(timer);
  }, [job]);

  if (!can(me, "EXPORT_DATA")) return null;

  const start = async () => {
    setBusy(true);
    setError(null);
    try {
      const filtros = { canal: filters.canal, vkorg: filters.vkorg, marca: filters.marca, region: filters.region,
        start_date: filters.start_date, end_date: filters.end_date, ...extra };
      const clean = Object.fromEntries(Object.entries(filtros).filter(([, v]) => v));
      setJob(await api.post<ExportJob>("/exports", { vista, filtros: clean, formato: "CSV" }));
    } catch (e) {
      setError(e instanceof ApiError && e.unauthorized ? t.export.noPermission
        : e instanceof ApiError ? errorText(i18n, e.code, e.message) : e instanceof Error ? e.message : t.export.error);
    } finally {
      setBusy(false);
    }
  };

  return (
    <div className="flex items-center gap-2 text-xs">
      <button type="button" onClick={start} disabled={busy || job?.status === "queued" || job?.status === "running"}
        className="rounded-md border border-line px-2.5 py-1 font-medium hover:bg-brand-wash disabled:opacity-50">
        {t.export.button}
      </button>
      {job && (job.status === "queued" || job.status === "running") && (
        <span role="status">{t.export.preparing(fmt.integer(job.row_count))}</span>
      )}
      {job?.status === "ready" && job.download_url && (
        <a href={job.download_url} className="font-medium text-brand-blue underline" rel="noopener">{t.export.download}</a>
      )}
      {job?.status === "failed" && <span role="alert" className="text-critical">{t.export.failed}</span>}
      {error && <span role="alert" className="text-critical">{error}</span>}
    </div>
  );
}
