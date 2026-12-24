import type { ReactNode } from "react";
import type { Me } from "@/lib/api/types";
import { FilterProvider } from "@/lib/filters/FilterContext";
import { SessionValueProvider } from "@/lib/session/SessionContext";

/** Sesión simulada: sin EXPORT_DATA salvo que la prueba asigne globalThis.__me. */
export function Providers({ children }: { children: ReactNode }) {
  const me = ((globalThis as { __me?: Me }).__me ?? null) as Me | null;
  return (
    <SessionValueProvider value={{ status: "success", data: me, error: null, refreshing: false, refetch: () => {} }}>
      <FilterProvider>{children}</FilterProvider>
    </SessionValueProvider>
  );
}
