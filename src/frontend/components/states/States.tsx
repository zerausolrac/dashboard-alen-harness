"use client";
import type { ReactNode } from "react";
import { useI18n } from "@/lib/i18n/I18nContext";

// Estados obligatorios de todo componente (SPEC regla 3): loading, empty, error, unauthorized.

export function LoadingState({ label }: { label?: string }) {
  const { t } = useI18n();
  return (
    <div role="status" aria-live="polite" className="flex min-h-40 items-center justify-center gap-3 text-sm text-ink-2">
      <span className="h-4 w-4 animate-spin rounded-full border-2 border-line border-t-brand" aria-hidden />
      {label ?? t.common.loading}
    </div>
  );
}

export function EmptyState({ message, children }: { message: string; children?: ReactNode }) {
  return (
    <div data-state="empty" className="flex min-h-40 flex-col items-center justify-center gap-2 rounded-lg border border-dashed border-line p-6 text-center text-sm text-ink-2">
      <p>{message}</p>
      {children}
    </div>
  );
}

export function ErrorState({ message, onRetry }: { message: string; onRetry?: () => void }) {
  const { t } = useI18n();
  return (
    <div role="alert" data-state="error" className="flex flex-wrap items-center justify-between gap-3 rounded-lg border border-critical/40 bg-critical/10 p-4 text-sm">
      <p className="flex items-center gap-2">
        <span aria-hidden className="font-bold text-critical">!</span>
        <span>{message}</span>
      </p>
      {onRetry && (
        <button type="button" onClick={onRetry} className="rounded-md border border-line bg-surface px-3 py-1.5 font-medium hover:bg-brand-wash">
          {t.common.retry}
        </button>
      )}
    </div>
  );
}

export function UnauthorizedState({ message }: { message?: string }) {
  const { t } = useI18n();
  return (
    <div role="alert" data-state="unauthorized" className="flex min-h-40 flex-col items-center justify-center gap-1 rounded-lg border border-line bg-surface p-6 text-center text-sm">
      <p className="font-semibold">{t.common.unauthorizedTitle}</p>
      <p className="text-ink-2">{message ?? t.common.unauthorizedMsg}</p>
    </div>
  );
}
