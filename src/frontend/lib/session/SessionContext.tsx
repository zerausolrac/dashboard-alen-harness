"use client";
import { createContext, useContext, type ReactNode } from "react";
import { api } from "@/lib/api/client";
import type { Me, Permiso } from "@/lib/api/types";
import { useApiResource, type Resource } from "@/lib/hooks/useApiResource";

const SessionContext = createContext<Resource<Me> | null>(null);

export function SessionProvider({ children }: { children: ReactNode }) {
  const me = useApiResource<Me>("me", (signal) => api.get<Me>("/me", undefined, signal), () => false);
  return <SessionContext.Provider value={me}>{children}</SessionContext.Provider>;
}

export function useSession(): Resource<Me> {
  const ctx = useContext(SessionContext);
  if (!ctx) throw new Error("useSession requiere <SessionProvider>");
  return ctx;
}

/** Solo cosmético (ocultar navegación). La autorización real ocurre en la API. */
export function can(me: Me | null, permiso: Permiso): boolean {
  return !!me?.permisos.includes(permiso);
}

/** Inyección directa del valor de sesión (pruebas y storybooks). */
export const SessionValueProvider = SessionContext.Provider;
