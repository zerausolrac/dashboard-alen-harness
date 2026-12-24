"use client";
import { useI18n } from "@/lib/i18n/I18nContext";

// Estado = color reservado + ícono + etiqueta (nunca solo color). La etiqueta viene del diccionario.
const STYLES = {
  ROJO: { color: "var(--status-critical)", icon: "▲" },
  AMARILLO: { color: "var(--status-warning)", icon: "●" },
  VERDE: { color: "var(--status-good)", icon: "✓" },
  CRITICO_QUIEBRE: { color: "var(--status-critical)", icon: "▲" },
  BAJO_REORDEN: { color: "var(--status-warning)", icon: "●" },
  OPTIMO: { color: "var(--status-good)", icon: "✓" },
  SOBRESTOCK: { color: "var(--status-serious)", icon: "◆" },
  ALTO: { color: "var(--status-critical)", icon: "▲" },
  MEDIO: { color: "var(--status-warning)", icon: "●" },
  BAJO: { color: "var(--status-good)", icon: "✓" },
} as const;

export type StatusKey = keyof typeof STYLES;

export function StatusBadge({ status }: { status: StatusKey }) {
  const { t } = useI18n();
  const s = STYLES[status];
  return (
    <span className="inline-flex items-center gap-1.5 whitespace-nowrap rounded-full border border-line px-2 py-0.5 text-xs font-medium">
      <span aria-hidden style={{ color: s.color }}>{s.icon}</span>
      {t.status[status]}
    </span>
  );
}
