"use client";
import Link from "next/link";
import type { ReactNode } from "react";
import type { CanalFiltro, Me } from "@/lib/api/types";
import type { ResourceStatus } from "@/lib/hooks/useApiResource";
import { ErrorState, LoadingState, UnauthorizedState } from "@/components/states/States";
import { LanguageToggle } from "@/components/ui/LanguageToggle";
import { useI18n } from "@/lib/i18n/I18nContext";
import { NAV, permisoDeRuta } from "./navigation";

export interface AlEnDashboardShellProps {
  currentUser: Me | null;
  sessionStatus: ResourceStatus;
  activeVkorg: string | null;
  route: string;
  canal: CanalFiltro;
  onCanalChange: (c: CanalFiltro) => void;
  onVkorgChange: (v: string | null) => void;
  onRetry?: () => void;
  filterBar?: ReactNode;
  children: ReactNode;
}

/**
 * Marco principal (SPEC §8). Estados: loading | ready | unauthorized.
 * No renderiza ningún módulo hasta validar la sesión y los permisos del usuario.
 */
export function AlEnDashboardShell(props: AlEnDashboardShellProps) {
  const { currentUser, sessionStatus, activeVkorg, route, canal, onCanalChange, onVkorgChange, onRetry, filterBar, children } = props;
  const { t } = useI18n();

  if (sessionStatus === "loading") {
    return <main className="p-10"><LoadingState label={t.shell.validating} /></main>;
  }
  if (sessionStatus === "error") {
    return <main className="p-10"><ErrorState message={t.shell.sessionError} onRetry={onRetry} /></main>;
  }
  if (sessionStatus === "unauthorized" || !currentUser || currentUser.permisos.length === 0) {
    return (
      <main className="mx-auto max-w-lg p-10">
        <UnauthorizedState message={t.shell.loginPrompt} />
        <p className="mt-4 text-center text-sm"><Link className="text-brand-blue underline" href="/login">{t.shell.goLogin}</Link></p>
      </main>
    );
  }

  const nav = NAV.filter((n) => currentUser.permisos.includes(n.permiso));
  const required = permisoDeRuta(route);
  const allowed = required === null || currentUser.permisos.includes(required);
  const vkorgs = currentUser.vkorgs_asignados;
  // El selector de canal solo ofrece canales alcanzables con los vkorg asignados.
  const canales: CanalFiltro[] = ["ALL", "B2C", "B2B"].filter((c) =>
    c === "ALL" || vkorgs.some((v) => (v === "2000" ? "B2B" : "B2C") === c)) as CanalFiltro[];

  return (
    <div className="flex min-h-screen">
      <aside className="hidden w-56 shrink-0 flex-col border-r border-line bg-surface p-4 md:flex">
        <p className="mb-6 text-lg font-bold text-brand">AlEn <span className="text-brand-blue">Analytics Hub</span></p>
        <nav aria-label={t.shell.modules} className="flex flex-col gap-1">
          {nav.map((n) => {
            const active = route.startsWith(n.href);
            return (
              <Link key={n.href} href={n.href} aria-current={active ? "page" : undefined}
                className={`rounded-md px-3 py-2 text-sm ${active ? "bg-brand-wash font-semibold text-brand" : "hover:bg-brand-wash"}`}>
                {t.nav[n.label]}
              </Link>
            );
          })}
        </nav>
        <div className="mt-auto text-xs text-ink-2">
          <p className="truncate" title={currentUser.email}>{currentUser.email}</p>
          <p>{t.shell.role}: {currentUser.rol}</p>
        </div>
      </aside>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="flex flex-wrap items-center gap-4 border-b border-line bg-surface px-6 py-3">
          <div role="radiogroup" aria-label={t.shell.canal} className="inline-flex rounded-lg border border-line p-0.5 text-sm">
            {canales.map((c) => (
              <button key={c} type="button" role="radio" aria-checked={canal === c} onClick={() => onCanalChange(c)}
                className={`rounded-md px-3 py-1.5 ${canal === c ? "bg-brand text-white" : "hover:bg-brand-wash"}`}>
                {t.canal[c]}
              </button>
            ))}
          </div>
          {vkorgs.length > 1 && (
            <label className="flex items-center gap-2 text-sm">
              <span className="text-ink-2">{t.shell.salesOrg}</span>
              <select value={activeVkorg ?? ""} onChange={(e) => onVkorgChange(e.target.value || null)}
                className="rounded-md border border-line bg-surface px-2 py-1.5">
                <option value="">{t.shell.allAssigned}</option>
                {vkorgs.map((v) => <option key={v} value={v}>{t.vkorg[v] ?? v}</option>)}
              </select>
            </label>
          )}
          {vkorgs.length === 1 && <span className="text-sm text-ink-2">{t.shell.salesOrg}: {t.vkorg[vkorgs[0]] ?? vkorgs[0]}</span>}
          <LanguageToggle className="ml-auto" />
        </header>
        {filterBar}
        <main className="flex-1 p-6">{allowed ? children : <UnauthorizedState />}</main>
      </div>
    </div>
  );
}
