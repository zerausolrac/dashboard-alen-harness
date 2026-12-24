import { render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it } from "vitest";
import { CrossSellMatrix } from "@/components/modules/CrossSellMatrix";
import { DailySalesModule } from "@/components/modules/DailySalesModule";
import { PredictiveAiStudio, SKU_EN_MADURACION } from "@/components/modules/PredictiveAiStudio";
import { ROUTES_ERROR, SupplyAndRoutesView } from "@/components/modules/SupplyAndRoutesView";
import type { DemandForecast } from "@/lib/api/types";
import { crossSell, forecast, inventory, marketing, owner, routes, sales } from "./fixtures";
import { res } from "./helpers";
import { Providers } from "./providers";

afterEach(() => { (globalThis as { __me?: unknown }).__me = undefined; });

describe("DailySalesModule", () => {
  it("muestra KPIs en MXN y volúmenes separados por unidad", () => {
    render(<Providers><DailySalesModule salesData={res("success", sales)} /></Providers>);
    expect(screen.getByText("$5,000")).toBeInTheDocument();
    expect(screen.getByText("22 CJ")).toBeInTheDocument();
    expect(screen.getByText("2.5 TON")).toBeInTheDocument();
    expect(screen.getByText("Incluye plan 2027")).toBeInTheDocument();
  });

  it("conserva el render previo atenuado durante la recarga", () => {
    const { container } = render(<Providers><DailySalesModule salesData={res("success", sales, { refreshing: true })} /></Providers>);
    expect(container.querySelector("[aria-busy='true']")).not.toBeNull();
  });

  it("botón de exportar solo con EXPORT_DATA (cosmético; la API valida)", () => {
    const { unmount } = render(<Providers><DailySalesModule salesData={res("success", sales)} /></Providers>);
    expect(screen.queryByRole("button", { name: "Exportar CSV" })).toBeNull();
    unmount();
    (globalThis as { __me?: unknown }).__me = owner;
    render(<Providers><DailySalesModule salesData={res("success", sales)} /></Providers>);
    expect(screen.getByRole("button", { name: "Exportar CSV" })).toBeInTheDocument();
  });
});

describe("CrossSellMatrix", () => {
  it("resalta combos de alto impacto (Cloralex + Pinol)", () => {
    const { container } = render(<Providers><CrossSellMatrix crossSellData={res("success", crossSell)} canal="Consumo B2C" /></Providers>);
    const rows = container.querySelectorAll("tbody tr");
    expect(rows[0].getAttribute("data-high-impact")).toBe("true");
    expect(rows[1].getAttribute("data-high-impact")).toBe("false");
    expect(within(rows[0] as HTMLElement).getByText("Alto impacto")).toBeInTheDocument();
  });

  it("muestra el aviso de fallback por historial insuficiente", () => {
    const data = { ...crossSell, fallback: "TOP_SEGMENTO" as const, mensaje: "Microdyn no tiene historial suficiente en B2C" };
    render(<Providers><CrossSellMatrix crossSellData={res("success", data)} canal="Consumo B2C" /></Providers>);
    expect(screen.getByText(/no tiene historial suficiente/)).toBeInTheDocument();
  });
});

describe("SupplyAndRoutesView", () => {
  it("DR-3: si fallan las rutas, banner + reintento sin bloquear el inventario", () => {
    render(<Providers><SupplyAndRoutesView inventoryData={res("success", inventory)} routesData={res("error")} /></Providers>);
    expect(screen.getByText(ROUTES_ERROR)).toBeInTheDocument();
    expect(screen.getByRole("button", { name: "Reintentar" })).toBeInTheDocument();
    expect(screen.getByText("Planta Santa Catarina (Matriz)", { selector: "p" })).toBeInTheDocument();
  });

  it("alerta roja cuando DOH < lead time aunque el estatus no sea crítico", () => {
    const { container } = render(<Providers><SupplyAndRoutesView inventoryData={res("success", inventory)} routesData={res("success", routes)} /></Providers>);
    expect(container.querySelector("[data-alert='red']")).not.toBeNull();
    expect(container.querySelector("[data-semaforo='ROJO']")).not.toBeNull();
    expect(screen.getByText("86.4%")).toBeInTheDocument();
  });
});

describe("PredictiveAiStudio", () => {
  const studio = (fc: DemandForecast) => (
    <Providers>
      <PredictiveAiStudio forecastData={res("success", fc)} marketingData={res("success", marketing)} canal="Consumo B2C"
        horizonte={90} onHorizonteChange={() => {}} riesgo={null} onRiesgoChange={() => {}} />
    </Providers>
  );

  it("SKU sin inferencia se etiqueta y no se grafica como cero", () => {
    render(studio({ ...forecast, pronostico: [], estado_modelo: "SKU_EN_MADURACION", mensaje: SKU_EN_MADURACION }));
    expect(screen.getByText(SKU_EN_MADURACION)).toBeInTheDocument();
    expect(screen.queryByRole("img", { name: /Demanda real y pronosticada/ })).toBeNull();
  });

  it("con pronóstico muestra la gráfica y clientes accionables", () => {
    render(studio(forecast));
    expect(screen.getByRole("img", { name: /Demanda real y pronosticada/ })).toBeInTheDocument();
    expect(screen.getByText("Abarrotera Puebla 007")).toBeInTheDocument();
  });
});

describe("highImpactKeys", () => {
  it("solo la mejor regla por par insignia + lift ≥ 2", async () => {
    const { highImpactKeys } = await import("@/components/modules/CrossSellMatrix");
    const base = crossSell.pairs[0];
    const pairs = [
      base,
      { ...base, producto_a: "ALEN-CLX-002", lift: 1.3 },               // misma marca-par, peor lift
      { ...base, producto_a: "ALEN-PIN-002", producto_b: "ALEN-CLX-001", marca_a: "Pinol", marca_b: "Cloralex", lift: 1.4 },
      { ...crossSell.pairs[1], lift: 2.4 },                              // Flash→Sultán con lift alto
    ];
    const keys = highImpactKeys(pairs);
    expect(keys.size).toBe(2);
    expect(keys.has(`1000|ALEN-CLX-001|ALEN-PIN-002`)).toBe(true);
    expect(keys.has(`1000|ALEN-FLA-001|ALEN-SUL-001`)).toBe(true);
  });
});
