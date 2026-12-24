import { expect, test, type Page } from "@playwright/test";

async function loginAs(page: Page, who: string) {
  await page.addInitScript((t) => sessionStorage.setItem("alen_token", t), `tok-${who}`);
}

test("Owner: venta diaria con KPIs y gráfica B2C vs B2B", async ({ page }) => {
  await loginAs(page, "owner");
  await page.goto("/comercial");
  await expect(page.getByText("Venta neta", { exact: true })).toBeVisible();
  await expect(page.getByRole("img", { name: "Venta neta diaria por canal (MXN)" })).toBeVisible();
  await expect(page.getByRole("button", { name: "Exportar CSV" })).toBeVisible();
});

test("Viewer: sin Cross-Sell / AI en navegación y bloqueo en ruta directa", async ({ page }) => {
  await loginAs(page, "viewer");
  await page.goto("/comercial");
  const nav = page.getByRole("navigation", { name: "Módulos" });
  await expect(nav.getByText("Comercial")).toBeVisible();
  await expect(nav.getByText("AI Predictiva")).toHaveCount(0);
  await expect(page.getByRole("button", { name: "Exportar CSV" })).toHaveCount(0);
  await page.goto("/ai-predictiva");
  await expect(page.getByText("Acceso restringido")).toBeVisible();
});

test("Sin token: unauthorized", async ({ page }) => {
  await page.goto("/comercial");
  await expect(page.getByText("Acceso restringido")).toBeVisible();
});

test("Filtros sincronizan módulos: Industrial B2B en cross-sell", async ({ page }) => {
  await loginAs(page, "owner");
  await page.goto("/cross-sell");
  await page.getByRole("radio", { name: "Industrial B2B" }).click();
  await expect(page.getByText("Afinidad de productos · Industrial B2B")).toBeVisible();
  await expect(page).toHaveURL(/canal=B2B/);
});

test("Idioma (SPEC §12 E7): EN traduce la interfaz y se conserva al navegar", async ({ page }) => {
  await loginAs(page, "owner");
  await page.goto("/comercial");
  await page.getByRole("radio", { name: "EN" }).click();
  await expect(page.getByRole("navigation", { name: "Modules" }).getByText("Supply & Routes")).toBeVisible();
  await expect(page.getByText("Net sales", { exact: true })).toBeVisible();
  await expect(page.locator("html")).toHaveAttribute("lang", "en-US");
  await page.goto("/abasto-rutas");
  await expect(page.getByRole("heading", { name: "Supply & routes" })).toBeVisible();
  await page.getByRole("radio", { name: "ES" }).click();
  await expect(page.getByRole("heading", { name: "Abastecimiento y rutas" })).toBeVisible();
});

test("Mapa de entregas (SPEC §12 E8): mapa o tabla con flujos planta → ciudad", async ({ page }) => {
  await loginAs(page, "owner");
  await page.goto("/abasto-rutas");
  await expect(page.getByRole("heading", { name: "Mapa de entregas" })).toBeVisible();
  // Con API key se ve el mapa y el selector Mapa/Tabla; sin key, el aviso y directamente la tabla.
  const toggle = page.getByRole("group", { name: "Vista" });
  await expect(toggle.or(page.getByText(/Mapa no configurado/))).toBeVisible();
  if (await toggle.count()) {
    await expect(page.getByRole("region", { name: /Mapa de entregas de plantas/ })).toBeVisible();
    await toggle.getByRole("button", { name: "Tabla" }).click();
  }
  await expect(page.getByRole("columnheader", { name: "Destino" })).toBeVisible();
  await expect(page.getByRole("cell", { name: "Monterrey" }).first()).toBeVisible();
});
