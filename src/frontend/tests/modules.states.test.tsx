import { fireEvent, render, screen } from "@testing-library/react";
import type { ReactElement } from "react";
import { describe, expect, it } from "vitest";
import { CROSS_SELL_EMPTY, CrossSellMatrix } from "@/components/modules/CrossSellMatrix";
import { DailySalesModule, SALES_EMPTY } from "@/components/modules/DailySalesModule";
import { FORECAST_EMPTY, MARKETING_EMPTY, PredictiveAiStudio } from "@/components/modules/PredictiveAiStudio";
import { INVENTORY_EMPTY, ROUTES_EMPTY, SupplyAndRoutesView } from "@/components/modules/SupplyAndRoutesView";
import type { Resource, ResourceStatus } from "@/lib/hooks/useApiResource";
import { res } from "./helpers";
import { Providers } from "./providers";

// SPEC regla 3: todo componente implementa loading, empty, error y unauthorized.
type Case = { name: string; render: (r: Resource<never>) => ReactElement; empty: string[] };

const CASES: Case[] = [
  { name: "DailySalesModule", render: (r) => <DailySalesModule salesData={r} />, empty: [SALES_EMPTY] },
  { name: "CrossSellMatrix", render: (r) => <CrossSellMatrix crossSellData={r} canal="Consumo B2C" />, empty: [CROSS_SELL_EMPTY] },
  { name: "SupplyAndRoutesView", render: (r) => <SupplyAndRoutesView inventoryData={r} routesData={r} />, empty: [INVENTORY_EMPTY, ROUTES_EMPTY] },
  {
    name: "PredictiveAiStudio",
    render: (r) => <PredictiveAiStudio forecastData={r} marketingData={r} canal="Consumo B2C" horizonte={90} onHorizonteChange={() => {}} riesgo={null} onRiesgoChange={() => {}} />,
    empty: [FORECAST_EMPTY, MARKETING_EMPTY],
  },
];

const ui = (el: ReactElement) => render(<Providers>{el}</Providers>);

describe.each(CASES)("$name", ({ render: r, empty }) => {
  const at = (s: ResourceStatus) => res<never>(s);

  it("loading", () => {
    ui(r(at("loading")));
    expect(screen.getAllByRole("status").length).toBeGreaterThan(0);
  });

  it("empty muestra el mensaje del SPEC", () => {
    ui(r(at("empty")));
    for (const msg of empty) expect(screen.getByText(msg)).toBeInTheDocument();
  });

  it("error con reintento", () => {
    const resource = at("error");
    ui(r(resource));
    const buttons = screen.getAllByRole("button", { name: "Reintentar" });
    fireEvent.click(buttons[0]);
    expect(resource.refetch).toHaveBeenCalled();
  });

  it("unauthorized", () => {
    ui(r(at("unauthorized")));
    expect(screen.getAllByText("Acceso restringido").length).toBeGreaterThan(0);
  });
});

it("DR-1: el mensaje vacío es literal del SPEC", () => {
  expect(SALES_EMPTY).toBe("Sin transacciones registradas para esta selección");
});
