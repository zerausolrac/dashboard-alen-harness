"use client";
import { ResourceView } from "@/components/states/ResourceView";
import { Card } from "@/components/ui/Card";
import { ExportButton } from "@/components/ui/ExportButton";
import type { CrossSell, CrossSellPair } from "@/lib/api/types";
import type { Resource } from "@/lib/hooks/useApiResource";
import { DICTIONARIES } from "@/lib/i18n/dictionaries";
import { useI18n } from "@/lib/i18n/I18nContext";

export const CROSS_SELL_EMPTY = DICTIONARIES.es.crossSell.empty;
const HIGH_LIFT = 2;
const SIGNATURE = [["Cloralex", "Pinol"], ["Cloralex", "Ensueño"], ["Citrex", "Microdyn"]];

const pairKey = (p: CrossSellPair) => `${p.vkorg}|${p.producto_a}|${p.producto_b}`;
const isSignature = (p: CrossSellPair) =>
  SIGNATURE.some(([a, b]) => (p.marca_a === a && p.marca_b === b) || (p.marca_a === b && p.marca_b === a));

/**
 * Combos de alto impacto (SPEC §8, ej. Cloralex + Pinol): reglas con lift ≥ 2 y, por cada
 * par de marcas insignia, solo su mejor regla. Así el resaltado es selectivo y no cubre toda la tabla.
 */
export function highImpactKeys(pairs: CrossSellPair[]): Set<string> {
  const out = new Set(pairs.filter((p) => p.lift >= HIGH_LIFT).map(pairKey));
  const best = new Map<string, CrossSellPair>();
  for (const p of pairs.filter(isSignature)) {
    const brands = [p.marca_a, p.marca_b].sort().join("+");
    const cur = best.get(brands);
    if (!cur || p.lift > cur.lift || (p.lift === cur.lift && p.frecuencia > cur.frecuencia)) best.set(brands, p);
  }
  for (const p of best.values()) out.add(pairKey(p));
  return out;
}

function Content({ data, canal }: { data: CrossSell; canal: string }) {
  const { t, fmt } = useI18n();
  const c = t.crossSell;
  const high = highImpactKeys(data.pairs);
  return (
    <div className="flex flex-col gap-4">
      {data.fallback && (
        <p role="status" className="rounded-lg border border-line bg-brand-wash px-4 py-2 text-sm">{c.fallback ?? data.mensaje}</p>
      )}
      <Card title={c.affinityTitle(canal)} subtitle={c.affinitySubtitle} actions={<ExportButton vista="cross_sell" />}>
        {data.pairs.length === 0 ? <p className="text-sm text-ink-2">{c.noRules}</p> : (
          <div className="max-h-[28rem] overflow-auto">
            <table className="tabular w-full text-sm">
              <thead className="sticky top-0 bg-surface text-left text-xs text-ink-2">
                <tr><th className="py-1">{c.ifBuys}</th><th>{c.alsoBuys}</th><th className="text-right">{c.support}</th><th className="text-right">{c.confidence}</th><th className="text-right">{c.lift}</th><th /></tr>
              </thead>
              <tbody>
                {data.pairs.map((p) => {
                  const isHigh = high.has(pairKey(p));
                  return (
                    <tr key={pairKey(p)} data-high-impact={isHigh} className={`border-t border-line ${isHigh ? "bg-brand-wash" : ""}`}>
                      <td className="py-1.5"><span className="font-medium">{p.marca_a}</span><span className="block text-xs text-ink-2">{p.producto_a_desc}</span></td>
                      <td><span className="font-medium">{p.marca_b}</span><span className="block text-xs text-ink-2">{p.producto_b_desc}</span></td>
                      <td className="text-right">{fmt.pct(p.soporte, 2)}</td>
                      <td className="text-right">{fmt.pct(p.confianza)}</td>
                      <td className="text-right font-semibold">{p.lift.toFixed(2)}</td>
                      <td className="pl-2">{isHigh && <span className="rounded-full border border-brand px-2 py-0.5 text-xs font-medium text-brand">{c.highImpact}</span>}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </Card>
      <Card title={c.oppTitle} subtitle={c.oppSubtitle}>
        {data.oportunidades.length === 0 ? <p className="text-sm text-ink-2">{c.noOpp}</p> : (
          <table className="tabular w-full text-sm">
            <thead className="text-left text-xs text-ink-2">
              <tr><th className="py-1">{c.colCliente}</th><th>{c.colSubcanal}</th><th>{c.colOfrecer}</th><th className="text-right">{c.colPropension}</th><th>{c.colOrigen}</th></tr>
            </thead>
            <tbody>
              {data.oportunidades.map((o) => (
                <tr key={o.kunnr} className="border-t border-line">
                  <td className="py-1.5">{o.name1}<span className="block text-xs text-ink-2">{o.kunnr}</span></td>
                  <td>{o.subcanal}</td>
                  <td className="font-medium">{o.next_best_brand}</td>
                  <td className="text-right">{o.propension_compra_cruzada == null ? "—" : fmt.pct(o.propension_compra_cruzada * 100)}</td>
                  <td className="text-xs">{o.origen_recomendacion === "AFINIDAD" ? c.afinidad : c.topSegmento}</td>
                </tr>
              ))}
            </tbody>
          </table>
        )}
      </Card>
    </div>
  );
}

/** DR-2 — Estados: loading | success | empty | error (+ unauthorized). */
export function CrossSellMatrix({ crossSellData, canal }: { crossSellData: Resource<CrossSell>; canal: string }) {
  const { t } = useI18n();
  return (
    <ResourceView resource={crossSellData} emptyMessage={t.crossSell.empty}>
      {(data) => <Content data={data} canal={canal} />}
    </ResourceView>
  );
}
