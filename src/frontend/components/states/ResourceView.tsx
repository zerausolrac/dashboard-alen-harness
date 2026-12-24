"use client";
import type { ReactNode } from "react";
import { errorText, useI18n } from "@/lib/i18n/I18nContext";
import type { Resource } from "@/lib/hooks/useApiResource";
import { EmptyState, ErrorState, LoadingState, UnauthorizedState } from "./States";

interface Props<T> {
  resource: Resource<T>;
  emptyMessage: string;
  errorMessage?: string;
  /** Se renderiza también en "empty" si el módulo quiere mostrar contenido parcial. */
  children: (data: T) => ReactNode;
  emptyExtra?: (data: T | null) => ReactNode;
}

/** Renderiza el estado correcto. En refetch conserva el render previo atenuado (sin skeleton). */
export function ResourceView<T>({ resource, emptyMessage, errorMessage, children, emptyExtra }: Props<T>) {
  const i18n = useI18n();
  switch (resource.status) {
    case "loading":
      return <LoadingState />;
    case "unauthorized":
      return <UnauthorizedState />;
    case "error":
      return <ErrorState message={errorMessage ?? errorText(i18n, resource.errorCode, resource.error)} onRetry={resource.refetch} />;
    case "empty":
      return <EmptyState message={emptyMessage}>{emptyExtra?.(resource.data)}</EmptyState>;
    case "success":
      return (
        <div aria-busy={resource.refreshing} className={resource.refreshing ? "opacity-60 transition-opacity" : "transition-opacity"}>
          {children(resource.data as T)}
        </div>
      );
  }
}
