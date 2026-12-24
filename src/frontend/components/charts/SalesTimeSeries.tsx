"use client";
import { CartesianGrid, Legend, Line, LineChart, ReferenceLine, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { SalesChartRow } from "@/lib/charts/series";
import { FECHA_CORTE_REAL } from "@/lib/catalog";
import { useI18n } from "@/lib/i18n/I18nContext";
import { ChartTooltip } from "./ChartTooltip";

const SERIES = [
  { key: "B2C_real", color: "var(--series-b2c)", canal: "B2C", dash: undefined },
  { key: "B2C_plan", color: "var(--series-b2c)", canal: "B2C", dash: "6 4" },
  { key: "B2B_real", color: "var(--series-b2b)", canal: "B2B", dash: undefined },
  { key: "B2B_plan", color: "var(--series-b2b)", canal: "B2B", dash: "6 4" },
] as const;

function lastIndex(rows: SalesChartRow[], key: keyof SalesChartRow): number {
  let last = -1;
  rows.forEach((r, i) => { if (r[key] != null) last = i; });
  return last;
}

/**
 * Etiqueta directa de canal solo al final de su último tramo (real o plan), para que la
 * identidad no dependa solo del color y no choquen etiquetas en la línea de corte.
 */
function endLabel(rows: SalesChartRow[], key: keyof SalesChartRow, text: string, show: boolean) {
  const last = show ? lastIndex(rows, key) : -2;
  // eslint-disable-next-line react/display-name
  return (p: { index?: number; x?: number | string; y?: number | string }) =>
    p.index === last ? <text x={Number(p.x) + 6} y={Number(p.y)} dy={4} fontSize={11} fill="var(--text-primary)">{text}</text> : null;
}

export function SalesTimeSeries({ rows }: { rows: SalesChartRow[] }) {
  const { t, fmt } = useI18n();
  const present = SERIES.filter((s) => rows.some((r) => r[s.key] != null)); // el color sigue a la entidad
  // Por canal, el tramo que termina más a la derecha lleva la etiqueta.
  const lastSegment: Record<string, string> = {};
  for (const canal of ["B2C", "B2B"]) {
    const segs = present.filter((s) => s.canal === canal);
    const best = segs.reduce<(typeof segs)[number] | null>((a, b) => (!a || lastIndex(rows, b.key) > lastIndex(rows, a.key) ? b : a), null);
    if (best) lastSegment[canal] = best.key;
  }
  const crossesCutoff = rows.length > 0 && rows[0].fecha <= FECHA_CORTE_REAL && rows[rows.length - 1].fecha > FECHA_CORTE_REAL;
  return (
    <div className="h-80 w-full" aria-label={t.sales.chartAria} role="img">
      <ResponsiveContainer>
        <LineChart data={rows} margin={{ top: 8, right: 64, bottom: 4, left: 8 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="fecha" tickFormatter={(d: string) => d.slice(5)} minTickGap={32} stroke="var(--axis)" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
          <YAxis tickFormatter={fmt.mxnCompact} width={72} stroke="var(--axis)" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
          <Tooltip content={<ChartTooltip format={fmt.mxn} labelFormat={fmt.fecha} />} cursor={{ stroke: "var(--axis)", strokeWidth: 1 }} />
          <Legend iconType="plainline" itemSorter={null} wrapperStyle={{ fontSize: 12 }}
            formatter={(value: string) => <span style={{ color: "var(--text-secondary)" }}>{value}</span>} />
          {crossesCutoff && (
            <ReferenceLine x={FECHA_CORTE_REAL} stroke="var(--axis)" label={{ value: t.sales.planStart, position: "insideTopRight", fontSize: 11, fill: "var(--text-secondary)" }} />
          )}
          {present.map((s) => (
            <Line key={s.key} dataKey={s.key} name={t.sales.series[s.key]} stroke={s.color} strokeDasharray={s.dash} strokeWidth={2}
              dot={false} activeDot={{ r: 4, strokeWidth: 2, stroke: "var(--surface-1)" }} connectNulls={false} isAnimationActive={false}
              label={endLabel(rows, s.key, s.canal, s.key === lastSegment[s.canal])} />
          ))}
        </LineChart>
      </ResponsiveContainer>
    </div>
  );
}
