"use client";
import { createContext, useCallback, useContext, useEffect, useMemo, useState, type ReactNode } from "react";
import { makeFormatters, type Formatters } from "@/lib/format";
import { DICTIONARIES, INTL_LOCALE, LOCALES, type Dict, type Locale } from "./dictionaries";

/** Idioma de la interfaz (SPEC §12 E7). Español por defecto; la preferencia vive en localStorage. */
export const LOCALE_STORAGE_KEY = "alen_locale";

interface I18n {
  locale: Locale;
  setLocale: (l: Locale) => void;
  t: Dict;
  fmt: Formatters;
}

const ES: I18n = { locale: "es", setLocale: () => {}, t: DICTIONARIES.es, fmt: makeFormatters("es") };

// Sin proveedor (pruebas de componentes aislados) se usa español.
const I18nContext = createContext<I18n>(ES);

function storedLocale(): Locale | null {
  try {
    const v = window.localStorage.getItem(LOCALE_STORAGE_KEY);
    return LOCALES.includes(v as Locale) ? (v as Locale) : null;
  } catch {
    return null; // almacenamiento bloqueado por el navegador
  }
}

export function I18nProvider({ children }: { children: ReactNode }) {
  const [locale, set] = useState<Locale>("es");
  // Se lee después de montar para no desajustar la hidratación (el HTML del servidor sale en español).
  useEffect(() => {
    const l = storedLocale();
    if (l) set(l);
  }, []);
  useEffect(() => {
    document.documentElement.lang = INTL_LOCALE[locale];
  }, [locale]);

  const setLocale = useCallback((l: Locale) => {
    set(l);
    try {
      window.localStorage.setItem(LOCALE_STORAGE_KEY, l);
    } catch {
      /* sin persistencia: el cambio aplica solo a esta pestaña */
    }
  }, []);

  const value = useMemo<I18n>(
    () => ({ locale, setLocale, t: DICTIONARIES[locale], fmt: makeFormatters(locale) }),
    [locale, setLocale],
  );
  return <I18nContext.Provider value={value}>{children}</I18nContext.Provider>;
}

export function useI18n(): I18n {
  return useContext(I18nContext);
}

/**
 * Mensaje de error para el usuario. En español se conserva el mensaje del servidor;
 * en otros idiomas se traduce por error.code y, si no se conoce, se usa un genérico.
 */
export function errorText(i18n: Pick<I18n, "locale" | "t">, code: string | null | undefined, serverMessage: string | null | undefined): string {
  if (i18n.locale === "es") return serverMessage || i18n.t.common.errorLoading;
  return (code && i18n.t.apiErrors[code]) || i18n.t.common.errorLoading;
}
