import { fireEvent, render, screen } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { AlEnDashboardShell, type AlEnDashboardShellProps } from "@/components/shell/AlEnDashboardShell";
import { GlobalFilterBar } from "@/components/filters/GlobalFilterBar";
import { DEFAULT_FILTERS } from "@/lib/filters/FilterContext";
import { owner, viewer } from "./fixtures";

vi.mock("next/link", () => ({ default: ({ href, children, ...p }: { href: string; children: React.ReactNode }) => <a href={href} {...p}>{children}</a> }));

const base: AlEnDashboardShellProps = {
  currentUser: owner, sessionStatus: "success", activeVkorg: null, route: "/comercial", canal: "ALL",
  onCanalChange: vi.fn(), onVkorgChange: vi.fn(), children: <p>contenido-protegido</p>,
};

describe("AlEnDashboardShell", () => {
  it("bloquea el render hasta validar la sesión (loading)", () => {
    render(<AlEnDashboardShell {...base} currentUser={null} sessionStatus="loading" />);
    expect(screen.getByText("Validando sesión y permisos…")).toBeInTheDocument();
    expect(screen.queryByText("contenido-protegido")).toBeNull();
  });

  it("unauthorized sin sesión válida", () => {
    render(<AlEnDashboardShell {...base} currentUser={null} sessionStatus="unauthorized" />);
    expect(screen.getByText("Acceso restringido")).toBeInTheDocument();
    expect(screen.queryByText("contenido-protegido")).toBeNull();
  });

  it("ready: el Viewer solo ve Comercial y Abasto y Rutas", () => {
    render(<AlEnDashboardShell {...base} currentUser={viewer} />);
    const nav = screen.getByRole("navigation", { name: "Módulos" });
    expect(nav.textContent).toContain("Comercial");
    expect(nav.textContent).toContain("Abasto y Rutas");
    expect(nav.textContent).not.toContain("Cross-Sell");
    expect(nav.textContent).not.toContain("AI Predictiva");
    expect(screen.getByText("contenido-protegido")).toBeInTheDocument();
  });

  it("ruta sin permiso muestra unauthorized en lugar del módulo", () => {
    render(<AlEnDashboardShell {...base} currentUser={viewer} route="/ai-predictiva" />);
    expect(screen.queryByText("contenido-protegido")).toBeNull();
    expect(screen.getByText("Acceso restringido")).toBeInTheDocument();
  });

  it("el Viewer B2C no ve el canal Industrial B2B y no tiene selector de vkorg", () => {
    render(<AlEnDashboardShell {...base} currentUser={viewer} />);
    expect(screen.queryByRole("radio", { name: "Industrial B2B" })).toBeNull();
    expect(screen.queryByRole("combobox")).toBeNull();
  });

  it("selector de canal notifica el cambio", () => {
    const onCanalChange = vi.fn();
    render(<AlEnDashboardShell {...base} onCanalChange={onCanalChange} />);
    fireEvent.click(screen.getByRole("radio", { name: "Industrial B2B" }));
    expect(onCanalChange).toHaveBeenCalledWith("B2B");
  });
});

describe("GlobalFilterBar", () => {
  it("validating: un rango inválido no se propaga", () => {
    const onFilterChange = vi.fn();
    const { container } = render(<GlobalFilterBar filters={DEFAULT_FILTERS} onFilterChange={onFilterChange} />);
    fireEvent.change(screen.getByLabelText("Fecha inicial"), { target: { value: "2027-06-01" } });
    expect(container.firstElementChild?.getAttribute("data-state")).toBe("validating");
    expect(onFilterChange).not.toHaveBeenCalled();
    expect(screen.getByRole("alert").textContent).toMatch(/anterior/);
  });

  it("ready: año 2027 (plan) sincroniza el rango", () => {
    const onFilterChange = vi.fn();
    render(<GlobalFilterBar filters={DEFAULT_FILTERS} onFilterChange={onFilterChange} />);
    fireEvent.click(screen.getByRole("button", { name: /2027/ }));
    expect(onFilterChange).toHaveBeenCalledWith({ start_date: "2027-01-01", end_date: "2027-12-31" });
  });

  it("marcas disponibles según canal", () => {
    render(<GlobalFilterBar filters={{ ...DEFAULT_FILTERS, canal: "B2B" }} onFilterChange={vi.fn()} />);
    const options = Array.from((screen.getByLabelText("Marca") as HTMLSelectElement).options).map((o) => o.value);
    expect(options).toEqual(["", "Químicos", "Resinas"]);
  });
});
