import type { Permiso } from "@/lib/api/types";
import type { Dict } from "@/lib/i18n/dictionaries";

export interface NavItem { href: string; label: keyof Dict["nav"]; permiso: Permiso }

// Módulos del §8. El permiso solo oculta navegación: la API valida cada petición.
export const NAV: NavItem[] = [
  { href: "/comercial", label: "comercial", permiso: "VIEW_SALES" },
  { href: "/cross-sell", label: "crossSell", permiso: "VIEW_CROSS_SELL_AI" },
  { href: "/abasto-rutas", label: "abasto", permiso: "VIEW_SUPPLY_ROUTES" },
  { href: "/ai-predictiva", label: "ai", permiso: "VIEW_FORECAST" },
];

export function permisoDeRuta(route: string): Permiso | null {
  return NAV.find((n) => route.startsWith(n.href))?.permiso ?? null;
}
