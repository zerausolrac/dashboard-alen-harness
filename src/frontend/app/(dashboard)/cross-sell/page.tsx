"use client";
import { CrossSellMatrix } from "@/components/modules/CrossSellMatrix";
import { useFilters } from "@/lib/filters/FilterContext";
import { canalEspecifico, useCrossSell } from "@/lib/hooks/queries";
import { useI18n } from "@/lib/i18n/I18nContext";

export default function CrossSellPage() {
  const { filters } = useFilters();
  const data = useCrossSell(filters);
  const canal = canalEspecifico(filters);
  const { t } = useI18n();
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">{t.crossSell.page}</h1>
      {filters.canal === "ALL" && (
        <p className="text-sm text-ink-2">{t.crossSell.allNotice(t.canal.B2C, t.canal.B2B)}</p>
      )}
      {filters.marca && <p className="text-sm text-ink-2">{t.crossSell.brandBase} <b>{filters.marca}</b></p>}
      <CrossSellMatrix crossSellData={data} canal={t.canal[canal]} />
    </div>
  );
}
