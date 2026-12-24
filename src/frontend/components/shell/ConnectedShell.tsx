"use client";
import { usePathname } from "next/navigation";
import type { ReactNode } from "react";
import { GlobalFilterBar } from "@/components/filters/GlobalFilterBar";
import { useFilters } from "@/lib/filters/FilterContext";
import { useSession } from "@/lib/session/SessionContext";
import { AlEnDashboardShell } from "./AlEnDashboardShell";

export function ConnectedShell({ children }: { children: ReactNode }) {
  const me = useSession();
  const { filters, setFilters } = useFilters();
  const route = usePathname() ?? "/";
  return (
    <AlEnDashboardShell
      currentUser={me.data}
      sessionStatus={me.status}
      activeVkorg={filters.vkorg}
      route={route}
      canal={filters.canal}
      onCanalChange={(canal) => setFilters({ canal, marca: null })}
      onVkorgChange={(vkorg) => setFilters({ vkorg })}
      onRetry={me.refetch}
      filterBar={<GlobalFilterBar filters={filters} onFilterChange={setFilters} />}
    >
      {children}
    </AlEnDashboardShell>
  );
}
