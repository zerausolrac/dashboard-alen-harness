import type { Metadata } from "next";
import type { ReactNode } from "react";
import { I18nProvider } from "@/lib/i18n/I18nContext";
import "./globals.css";

export const metadata: Metadata = {
  title: "AlEn Analytics Hub",
  description: "BI comercial, supply chain y AI predictiva de Grupo AlEn",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="es-MX">
      <body>
        <I18nProvider>{children}</I18nProvider>
      </body>
    </html>
  );
}
