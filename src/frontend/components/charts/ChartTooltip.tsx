"use client";
// Tooltip compartido: el valor va primero y la serie después, con clave de línea (no caja).
// Recharts inserta el texto como nodos de texto (no innerHTML).

interface Row { name?: string | number; value?: unknown; color?: string; dataKey?: unknown; strokeDasharray?: string | number }

export function ChartTooltip({ active, payload, label, format, labelFormat }: {
  active?: boolean; payload?: Row[]; label?: string | number;
  format: (v: number) => string; labelFormat?: (l: string) => string;
}) {
  if (!active || !payload?.length) return null;
  const rows = payload.filter((p) => p.value !== null && p.value !== undefined);
  if (!rows.length) return null;
  return (
    <div className="rounded-lg border border-line bg-surface px-3 py-2 text-xs shadow-md">
      <p className="mb-1 text-ink-2">{labelFormat ? labelFormat(String(label)) : label}</p>
      {rows.map((r) => (
        <p key={String(r.dataKey)} className="flex items-center gap-2">
          <svg width="14" height="4" aria-hidden><line x1="0" y1="2" x2="14" y2="2" stroke={r.color} strokeWidth="2" strokeDasharray={r.strokeDasharray as string | undefined} /></svg>
          <span className="tabular font-semibold">
            {Array.isArray(r.value) ? `${format(r.value[0])} – ${format(r.value[1])}` : format(Number(r.value))}
          </span>
          <span className="text-ink-2">{r.name}</span>
        </p>
      ))}
    </div>
  );
}
