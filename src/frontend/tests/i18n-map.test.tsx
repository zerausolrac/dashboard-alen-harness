import { fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, describe, expect, it, vi } from "vitest";
import { DeliveriesMap } from "@/components/maps/DeliveriesMap";
import { SupplyAndRoutesView } from "@/components/modules/SupplyAndRoutesView";
import { AlEnDashboardShell } from "@/components/shell/AlEnDashboardShell";
import type { DeliveriesMap as MapData } from "@/lib/api/types";
import { DICTIONARIES } from "@/lib/i18n/dictionaries";
import { errorText, I18nProvider, LOCALE_STORAGE_KEY } from "@/lib/i18n/I18nContext";
import { aggregateCities, buildMapModel, otifBand, sqrtScale } from "@/lib/maps/deliveries";
import { owner } from "./fixtures";
import { res } from "./helpers";
import { Providers } from "./providers";

vi.mock("next/link", () => ({ default: ({ href, children, ...p }: { href: string; children: React.ReactNode }) => <a href={href} {...p}>{children}</a> }));

const STA = { werks: "PL01-STA-CATARINA", nombre_centro: "Planta Santa Catarina (Matriz)", tipo_centro: "PLANTA_PRODUCCION" as const, latitud: 25.67, longitud: -100.46, total_embarques: 150 };
const TOL = { werks: "PL03-TOLUCA", nombre_centro: "Planta Toluca", tipo_centro: "PLANTA_PRODUCCION" as const, latitud: 19.28, longitud: -99.66, total_embarques: 50 };
const flow = (werks: string, ciudad: string, n: number, otif: number | null, extra = {}) => ({
  werks_origen: werks, ciudad, region_destino: "Norte", pais: "MX", latitud: 25.4, longitud: -101, total_embarques: n,
  otif_pct: otif, en_ruta: 0, incidencias: 1, costo_promedio_flete: 5000, ...extra,
});
const DATA: MapData = {
  plantas: [STA, TOL],
  flujos: [flow(STA.werks, "Monterrey", 120, 92), flow(STA.werks, "Saltillo", 30, null, { en_ruta: 30 }), flow(TOL.werks, "Monterrey", 50, 70)],
  alcance: { vkorgs: ["1000"] },
};

afterEach(() => {
  window.localStorage.clear();
  document.documentElement.lang = "";
});

// ------------------------------------------------------------------ SPEC §12 E7 · idioma
describe("I18n (SPEC §12 E7)", () => {
  const shell = () => render(
    <I18nProvider>
      <AlEnDashboardShell currentUser={owner} sessionStatus="success" activeVkorg={null} route="/abasto-rutas" canal="ALL"
        onCanalChange={vi.fn()} onVkorgChange={vi.fn()}><p>contenido</p></AlEnDashboardShell>
    </I18nProvider>,
  );

  it("español por defecto y cambio a inglés desde el selector, con persistencia y <html lang>", () => {
    shell();
    expect(screen.getByRole("navigation", { name: "Módulos" }).textContent).toContain("Abasto y Rutas");
    fireEvent.click(screen.getByRole("radio", { name: "EN" }));
    const nav = screen.getByRole("navigation", { name: "Modules" });
    expect(nav.textContent).toContain("Supply & Routes");
    expect(nav.textContent).toContain("Predictive AI");
    expect(screen.getByRole("radio", { name: "Consumer B2C" })).toBeInTheDocument();
    expect(window.localStorage.getItem(LOCALE_STORAGE_KEY)).toBe("en");
    expect(document.documentElement.lang).toBe("en-US");
  });

  it("recupera el idioma guardado al montar", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en");
    shell();
    expect(await screen.findByRole("navigation", { name: "Modules" })).toBeInTheDocument();
  });

  it("ignora valores guardados inválidos", () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "fr");
    shell();
    expect(screen.getByRole("navigation", { name: "Módulos" })).toBeInTheDocument();
  });

  it("errores de API: en español el mensaje del servidor; en inglés se traduce por código", () => {
    const es = { locale: "es" as const, t: DICTIONARIES.es };
    const en = { locale: "en" as const, t: DICTIONARIES.en };
    expect(errorText(es, "TENANT_FORBIDDEN", "Sin acceso a la organización de ventas 2000")).toBe("Sin acceso a la organización de ventas 2000");
    expect(errorText(en, "TENANT_FORBIDDEN", "Sin acceso a la organización de ventas 2000")).toBe(DICTIONARIES.en.apiErrors.TENANT_FORBIDDEN);
    expect(errorText(en, "ALGO_NUEVO", "x")).toBe(DICTIONARIES.en.common.errorLoading);
  });

  it("ambos diccionarios tienen exactamente las mismas claves", () => {
    const keys = (o: object, p = ""): string[] => Object.entries(o).flatMap(([k, v]) =>
      v && typeof v === "object" && !Array.isArray(v) && p !== "apiErrors" && k !== "apiErrors" ? keys(v, `${p}${k}.`) : [`${p}${k}`]);
    expect(keys(DICTIONARIES.en).sort()).toEqual(keys(DICTIONARIES.es).sort());
  });
});

// ------------------------------------------------------------------ SPEC §12 E8 · mapa
describe("modelo del mapa (SPEC §12 E8)", () => {
  it("bandas de OTIF: ≥90 verde, 80–90 ámbar, <80 rojo y sin cerrados = sin color (nunca 0 %)", () => {
    expect([otifBand(95), otifBand(90), otifBand(85), otifBand(79.9), otifBand(null)]).toEqual(["good", "good", "warning", "critical", "none"]);
  });

  it("escala por raíz cuadrada acotada", () => {
    expect(sqrtScale(0, 100, 2, 10)).toBe(2);
    expect(sqrtScale(100, 100, 2, 10)).toBe(10);
    expect(sqrtScale(25, 100, 2, 10)).toBe(6);
    expect(sqrtScale(500, 100, 2, 10)).toBe(10);
  });

  it("agrega destinos que reciben de varias plantas y colorea plantas con el semáforo de inventario", () => {
    const cities = aggregateCities(DATA.flujos);
    expect(cities.find((c) => c.ciudad === "Monterrey")?.total_embarques).toBe(170);
    const m = buildMapModel(DATA, { "PL01-STA-CATARINA": "ROJO" });
    expect(m.plants.map((p) => p.semaforo)).toEqual(["ROJO", "NONE"]);
    expect(m.lines).toHaveLength(3);
    expect(m.lines.find((l) => l.flow.ciudad === "Saltillo")?.band).toBe("none");
    expect(Math.max(...m.lines.map((l) => l.weight))).toBe(10);
  });
});

describe("DeliveriesMap", () => {
  const ui = (el: React.ReactElement) => render(<Providers>{el}</Providers>);

  it("sin API key avisa 'no configurado' y muestra la tabla con los mismos datos", () => {
    ui(<DeliveriesMap mapData={res("success", DATA)} semaforos={{}} />);
    expect(screen.getByRole("status").textContent).toContain("Mapa no configurado");
    const rows = screen.getAllByRole("row").slice(1);
    expect(rows).toHaveLength(3);
    const saltillo = rows.find((r) => r.textContent?.includes("Saltillo"))!;
    expect(saltillo.getAttribute("data-otif")).toBe("none");
    expect(within(saltillo).getByText("—")).toBeInTheDocument(); // OTIF sin cerrados no se muestra como 0 %
  });

  it("estados empty y error propios", () => {
    const { unmount } = ui(<DeliveriesMap mapData={res<MapData>("empty", { ...DATA, flujos: [] })} semaforos={{}} />);
    expect(screen.getByText(DICTIONARIES.es.map.empty)).toBeInTheDocument();
    unmount();
    ui(<DeliveriesMap mapData={res<MapData>("error")} semaforos={{}} />);
    expect(screen.getByRole("alert").textContent).toContain(DICTIONARIES.es.map.error);
  });

  it("en SupplyAndRoutesView un error del mapa no bloquea inventario ni rutas", () => {
    ui(<SupplyAndRoutesView inventoryData={res("loading")} routesData={res("loading")} mapData={res<MapData>("error")} />);
    expect(screen.getByRole("heading", { name: DICTIONARIES.es.map.section })).toBeInTheDocument();
    expect(screen.getAllByRole("status")).toHaveLength(2); // inventario y rutas siguen cargando
    expect(screen.getByRole("alert").textContent).toContain(DICTIONARIES.es.map.error);
  });

  it("la tabla del mapa se traduce al inglés", async () => {
    window.localStorage.setItem(LOCALE_STORAGE_KEY, "en");
    render(<I18nProvider><Providers><DeliveriesMap mapData={res("success", DATA)} semaforos={{}} /></Providers></I18nProvider>);
    expect(await screen.findByRole("columnheader", { name: "Origin" })).toBeInTheDocument();
    expect(screen.getByRole("columnheader", { name: "In transit" })).toBeInTheDocument();
    expect(screen.getByRole("status").textContent).toContain("Map not configured");
  });
});
