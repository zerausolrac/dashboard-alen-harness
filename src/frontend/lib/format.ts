// Formatos de número y fecha según el idioma (SPEC §12 E7). La moneda siempre es MXN.
import { INTL_LOCALE, type Locale } from "@/lib/i18n/dictionaries";

export function makeFormatters(locale: Locale) {
  const tag = INTL_LOCALE[locale];
  const mxn = new Intl.NumberFormat(tag, { style: "currency", currency: "MXN", maximumFractionDigits: 0 });
  const mxnCompact = new Intl.NumberFormat(tag, { style: "currency", currency: "MXN", notation: "compact", maximumFractionDigits: 1 });
  const num = new Intl.NumberFormat(tag, { maximumFractionDigits: 1 });
  const int = new Intl.NumberFormat(tag, { maximumFractionDigits: 0 });
  const numCompact = new Intl.NumberFormat(tag, { notation: "compact", maximumFractionDigits: 1 });
  const nil = (v: number | null | undefined): v is null | undefined => v == null;
  return {
    mxn: (v: number | null | undefined) => (nil(v) ? "—" : mxn.format(v)),
    mxnCompact: (v: number | null | undefined) => (nil(v) ? "—" : mxnCompact.format(v)),
    number: (v: number | null | undefined) => (nil(v) ? "—" : num.format(v)),
    integer: (v: number | null | undefined) => (nil(v) ? "—" : int.format(v)),
    compact: (v: number | null | undefined) => (nil(v) ? "—" : numCompact.format(v)),
    pct: (v: number | null | undefined, digits = 1) => (nil(v) ? "—" : `${v.toFixed(digits)}%`),
    signedPct: (v: number | null | undefined) => (nil(v) ? "—" : `${v > 0 ? "+" : ""}${v.toFixed(1)}%`),
    fecha: (iso: string) => {
      const [y, m, d] = iso.split("-").map(Number);
      return new Date(Date.UTC(y, m - 1, d)).toLocaleDateString(tag, { day: "2-digit", month: "short", year: "numeric", timeZone: "UTC" });
    },
    /** "2026-06-15" → "jun 26" / "Jun 26" (ticks de eje temporal largo). */
    mes: (iso: string) => {
      const [y, m] = iso.split("-").map(Number);
      const mes = new Date(Date.UTC(y, m - 1, 1)).toLocaleDateString(tag, { month: "short", timeZone: "UTC" }).replace(".", "");
      return `${mes} ${String(y).slice(2)}`;
    },
  };
}

export type Formatters = ReturnType<typeof makeFormatters>;

// Formateadores en español (compatibilidad con código y pruebas existentes).
const es = makeFormatters("es");
export const formatMXN = es.mxn;
export const formatMXNCompact = es.mxnCompact;
export const formatNumber = es.number;
export const formatCompact = es.compact;
export const formatPct = es.pct;
export const formatSignedPct = es.signedPct;
export const formatFecha = es.fecha;
export const formatMes = es.mes;

export const UNIDAD_LABEL = { CJ: "Cajas", TON: "Toneladas" } as const;
