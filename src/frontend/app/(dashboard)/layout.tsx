"use client";
import type { ReactNode } from "react";
import { ConnectedShell } from "@/components/shell/ConnectedShell";
import { FilterProvider } from "@/lib/filters/FilterContext";
import { SessionProvider } from "@/lib/session/SessionContext";

export default function DashboardLayout({ children }: { children: ReactNode }) {
  return (
    <SessionProvider>
      <FilterProvider>
        <ConnectedShell>{children}</ConnectedShell>
      </FilterProvider>
    </SessionProvider>
  );
}
