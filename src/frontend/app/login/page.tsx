"use client";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { LanguageToggle } from "@/components/ui/LanguageToggle";
import { setToken } from "@/lib/api/session";
import { useI18n } from "@/lib/i18n/I18nContext";

/**
 * Inicio de sesión de DESARROLLO (API con AUTH_MODE=static).
 * En producción se reemplaza por Google Identity; la API rechaza AUTH_MODE=static si APP_ENV=production.
 */
export default function LoginPage() {
  const router = useRouter();
  const [token, setValue] = useState("");
  const { t } = useI18n();
  return (
    <main className="mx-auto mt-24 max-w-sm rounded-xl border border-line bg-surface p-6">
      <div className="flex items-start justify-between gap-3">
        <h1 className="text-lg font-semibold">AlEn Analytics Hub</h1>
        <LanguageToggle />
      </div>
      <p className="mt-1 text-sm text-ink-2">{t.login.devPrompt}</p>
      <form className="mt-4 flex flex-col gap-3" onSubmit={(e) => { e.preventDefault(); if (token.trim()) { setToken(token.trim()); router.push("/comercial"); } }}>
        <input type="password" aria-label={t.login.token} value={token} onChange={(e) => setValue(e.target.value)} autoComplete="off"
          className="rounded-md border border-line bg-surface px-3 py-2 text-sm" />
        <button type="submit" className="rounded-md bg-brand px-3 py-2 text-sm font-medium text-white">{t.login.enter}</button>
      </form>
    </main>
  );
}
