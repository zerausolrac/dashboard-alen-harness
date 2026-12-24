"use client";
import { useCallback, useEffect, useRef, useState } from "react";
import { ApiError } from "@/lib/api/client";

export type ResourceStatus = "loading" | "success" | "empty" | "error" | "unauthorized";

export interface Resource<T> {
  status: ResourceStatus;
  data: T | null;
  error: string | null;
  /** error.code de la API (para traducir el mensaje, SPEC §12 E7). */
  errorCode?: string | null;
  /** true mientras se recarga con datos previos visibles (sin parpadeo de skeleton). */
  refreshing: boolean;
  refetch: () => void;
}

/**
 * Estado obligatorio de todo componente (SPEC §0.3): loading | empty | error | unauthorized (+ success).
 * `key` serializa los parámetros; cambiarlo dispara una nueva carga.
 */
export function useApiResource<T>(
  key: string | null,
  fetcher: (signal: AbortSignal) => Promise<T>,
  isEmpty: (data: T) => boolean,
): Resource<T> {
  const [state, setState] = useState<Omit<Resource<T>, "refetch">>({
    status: "loading", data: null, error: null, refreshing: false,
  });
  const [nonce, setNonce] = useState(0);
  const fetcherRef = useRef(fetcher);
  const emptyRef = useRef(isEmpty);
  fetcherRef.current = fetcher;
  emptyRef.current = isEmpty;

  useEffect(() => {
    if (key === null) return;
    const ctrl = new AbortController();
    setState((s) => (s.data ? { ...s, refreshing: true } : { status: "loading", data: null, error: null, refreshing: false }));
    fetcherRef.current(ctrl.signal)
      .then((data) => {
        if (ctrl.signal.aborted) return;
        setState({ status: emptyRef.current(data) ? "empty" : "success", data, error: null, refreshing: false });
      })
      .catch((err: unknown) => {
        if (ctrl.signal.aborted) return;
        if (err instanceof ApiError && err.unauthorized) {
          setState({ status: "unauthorized", data: null, error: err.message, errorCode: err.code, refreshing: false });
        } else {
          const msg = err instanceof Error ? err.message : "Error inesperado";
          const code = err instanceof ApiError ? err.code : null;
          setState({ status: "error", data: null, error: msg, errorCode: code, refreshing: false });
        }
      });
    return () => ctrl.abort();
  }, [key, nonce]);

  const refetch = useCallback(() => setNonce((n) => n + 1), []);
  return { ...state, refetch };
}
