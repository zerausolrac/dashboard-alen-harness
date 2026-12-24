"use client";
import { DailySalesModule } from "@/components/modules/DailySalesModule";
import { useFilters } from "@/lib/filters/FilterContext";
import { useDailySales } from "@/lib/hooks/queries";
import { useI18n } from "@/lib/i18n/I18nContext";

export default function ComercialPage() {
  const { filters } = useFilters();
  const sales = useDailySales(filters);
  const { t } = useI18n();
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">{t.sales.page}</h1>
      <DailySalesModule salesData={sales} />
    </div>
  );
}
