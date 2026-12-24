"use client";
import { useState } from "react";
import { PredictiveAiStudio } from "@/components/modules/PredictiveAiStudio";
import type { Riesgo } from "@/lib/api/types";
import { useFilters } from "@/lib/filters/FilterContext";
import { canalEspecifico, useForecast, useMarketing } from "@/lib/hooks/queries";
import { useI18n } from "@/lib/i18n/I18nContext";

export default function AiPredictivaPage() {
  const { filters } = useFilters();
  const [horizonte, setHorizonte] = useState(90);
  const [riesgo, setRiesgo] = useState<Riesgo | null>(null);
  const forecast = useForecast(filters, horizonte);
  const marketing = useMarketing(filters, riesgo);
  const canal = canalEspecifico(filters);
  const { t } = useI18n();
  return (
    <div className="flex flex-col gap-4">
      <h1 className="text-xl font-semibold">{t.ai.page}</h1>
      {filters.canal === "ALL" && (
        <p className="text-sm text-ink-2">{t.ai.allNotice(t.canal.B2C)}</p>
      )}
      <PredictiveAiStudio forecastData={forecast} marketingData={marketing} canal={t.canal[canal]}
        horizonte={horizonte} onHorizonteChange={setHorizonte} riesgo={riesgo} onRiesgoChange={setRiesgo} />
    </div>
  );
}
