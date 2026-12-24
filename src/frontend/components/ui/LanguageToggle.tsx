"use client";
import { LOCALES } from "@/lib/i18n/dictionaries";
import { useI18n } from "@/lib/i18n/I18nContext";

/** Selector ES / EN (SPEC §12 E7). */
export function LanguageToggle({ className = "" }: { className?: string }) {
  const { locale, setLocale, t } = useI18n();
  return (
    <div role="radiogroup" aria-label={t.shell.language} className={`inline-flex rounded-lg border border-line p-0.5 text-xs ${className}`}>
      {LOCALES.map((l) => (
        <button key={l} type="button" role="radio" aria-checked={locale === l} lang={l} onClick={() => setLocale(l)}
          className={`rounded-md px-2 py-1 font-medium ${locale === l ? "bg-brand text-white" : "hover:bg-brand-wash"}`}>
          {l.toUpperCase()}
        </button>
      ))}
    </div>
  );
}
