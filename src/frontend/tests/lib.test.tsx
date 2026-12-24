import { act, renderHook, waitFor } from "@testing-library/react";
import type { ReactNode } from "react";
import { describe, expect, it, vi } from "vitest";
import { ApiError, buildQuery } from "@/lib/api/client";
import { mergeForecast, pivotSales } from "@/lib/charts/series";
import { useApiResource } from "@/lib/hooks/useApiResource";
import { mesDelRango } from "@/lib/hooks/queries";
import { DEFAULT_FILTERS, FilterProvider, useFilters } from "@/lib/filters/FilterContext";
import { forecast, sales } from "./fixtures";

describe("series", () => {
  it("pivotSales separa real y plan por canal", () => {
    const rows = pivotSales(sales.series);
    expect(rows).toEqual([
      { fecha: "2026-12-15", B2C_real: 1000, B2B_real: 3000, B2C_plan: null, B2B_plan: null },
      { fecha: "2026-12-20", B2C_real: null, B2B_real: null, B2C_plan: 1000, B2B_plan: null },
    ]);
  });

  it("mergeForecast conserva nulos (nunca 0)", () => {
    const rows = mergeForecast(forecast);
    const gap = rows.find((r) => r.fecha === "2026-12-18")!;
    expect(gap.pronostico).toBeNull();
    expect(gap.banda).toBeNull();
    expect(rows.find((r) => r.fecha === "2026-12-17")!.banda).toEqual([0, 900]);
  });
});

describe("client", () => {
  it("buildQuery omite parámetros vacíos", () => {
    expect(buildQuery({ canal: "B2C", marca: null, region: undefined, vkorg: "" })).toBe("?canal=B2C");
  });

  it("mesDelRango", () => {
    expect(mesDelRango(DEFAULT_FILTERS)).toBeNull();
    expect(mesDelRango({ ...DEFAULT_FILTERS, start_date: "2026-11-01", end_date: "2026-11-30" })).toBe("2026-11");
  });
});

describe("useApiResource", () => {
  it("403 → unauthorized", async () => {
    const { result } = renderHook(() => useApiResource("k", () => Promise.reject(new ApiError(403, "FORBIDDEN", "x")), () => false));
    await waitFor(() => expect(result.current.status).toBe("unauthorized"));
  });

  it("503 → error y refetch recupera", async () => {
    let fail = true;
    const { result } = renderHook(() => useApiResource("k", () => (fail ? Promise.reject(new ApiError(503, "DATA_SOURCE_UNAVAILABLE", "caído")) : Promise.resolve([1])), (d) => d.length === 0));
    await waitFor(() => expect(result.current.status).toBe("error"));
    fail = false;
    act(() => result.current.refetch());
    await waitFor(() => expect(result.current.status).toBe("success"));
  });

  it("respuesta vacía → empty", async () => {
    const { result } = renderHook(() => useApiResource("k", () => Promise.resolve([] as number[]), (d) => d.length === 0));
    await waitFor(() => expect(result.current.status).toBe("empty"));
  });

  it("key null no dispara la petición (filtros inválidos)", () => {
    let called = false;
    renderHook(() => useApiResource(null, () => { called = true; return Promise.resolve(1); }, () => false));
    expect(called).toBe(false);
  });
});

describe("FilterProvider", () => {
  const wrapper = ({ children }: { children: ReactNode }) => <FilterProvider>{children}</FilterProvider>;

  it("no toca la URL al montar y la sincroniza después del render, no dentro del updater", async () => {
    window.history.replaceState(null, "", "/comercial");
    const spy = vi.spyOn(window.history, "replaceState");
    const { result } = renderHook(() => useFilters(), { wrapper });
    expect(spy).not.toHaveBeenCalled();

    act(() => result.current.setFilters({ canal: "B2B" }));
    expect(result.current.filters.canal).toBe("B2B");
    await waitFor(() => expect(window.location.search).toContain("canal=B2B"));
    // Una sola escritura por cambio (antes, StrictMode/updaters podían repetirla durante el render).
    expect(spy).toHaveBeenCalledTimes(1);
    spy.mockRestore();
  });

  it("lee los filtros iniciales desde la URL", async () => {
    window.history.replaceState(null, "", "/comercial?canal=B2C&vkorg=1000");
    const { result } = renderHook(() => useFilters(), { wrapper });
    await waitFor(() => expect(result.current.filters.vkorg).toBe("1000"));
    expect(result.current.filters.canal).toBe("B2C");
  });
});
