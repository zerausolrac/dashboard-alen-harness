"use client";
import { SupplyAndRoutesView } from "@/components/modules/SupplyAndRoutesView";
import { useFilters } from "@/lib/filters/FilterContext";
import { mesDelRango, useDeliveriesMap, useInventory, useRoutes } from "@/lib/hooks/queries";
import { useI18n } from "@/lib/i18n/I18nContext";

export default function AbastoRutasPage() {
  const { filters } = useFilters();
  const inventory = useInventory(filters);
  const routes = useRoutes(filters);
  const map = useDeliveriesMap(filters);
  const { t } = useI18n();
  const mes = mesDelRango(filters);
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">{t.supply.page}</h1>
      <p className="text-sm text-ink-2">{t.supply.intro(mes)}</p>
      <SupplyAndRoutesView inventoryData={inventory} routesData={routes} mapData={map} />
    </div>
  );
}
