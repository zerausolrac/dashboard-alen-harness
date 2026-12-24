"use client";
import { Area, CartesianGrid, ComposedChart, Legend, Line, ResponsiveContainer, Tooltip, XAxis, YAxis } from "recharts";
import type { ForecastChartRow } from "@/lib/charts/series";
import { useI18n } from "@/lib/i18n/I18nContext";
import { ChartTooltip } from "./ChartTooltip";

/** Real vs pronóstico con banda de confianza. Los nulos se dibujan como huecos, nunca como 0. */
export function ForecastBandChart({ rows, unidad }: { rows: ForecastChartRow[]; unidad: string }) {
  const { t, fmt } = useI18n();
  return (
    <div className="h-80 w-full" role="img" aria-label={t.ai.chartAria(unidad)}>
      <ResponsiveContainer>
        <ComposedChart data={rows} margin={{ top: 8, right: 16, bottom: 4, left: 8 }}>
          <CartesianGrid vertical={false} stroke="var(--grid)" />
          <XAxis dataKey="fecha" tickFormatter={fmt.mes} minTickGap={40} stroke="var(--axis)" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
          <YAxis tickFormatter={fmt.compact} width={56} stroke="var(--axis)" tick={{ fill: "var(--text-secondary)", fontSize: 11 }} />
          <Tooltip content={<ChartTooltip format={fmt.number} labelFormat={fmt.fecha} />} cursor={{ stroke: "var(--axis)", strokeWidth: 1 }} />
          <Legend iconType="plainline" itemSorter={null} wrapperStyle={{ fontSize: 12 }}
            formatter={(value: string) => <span style={{ color: "var(--text-secondary)" }}>{value}</span>} />
          <Area dataKey="banda" legendType="rect" name={t.ai.band} fill="var(--series-band)" stroke="none" connectNulls={false} isAnimationActive={false} />
          <Line dataKey="real" name={t.ai.real} stroke="var(--series-b2c)" strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false} />
          <Line dataKey="pronostico" name={t.ai.forecast} stroke="var(--series-b2c)" strokeDasharray="6 4" strokeWidth={2} dot={false} connectNulls={false} isAnimationActive={false} />
        </ComposedChart>
      </ResponsiveContainer>
    </div>
  );
}
