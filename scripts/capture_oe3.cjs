const { chromium } = require("../frontend/node_modules/playwright");
const path = require("path");
const fs = require("fs");

const outDir = path.resolve(__dirname, "..", "docs", "capturas", "oe3");
fs.mkdirSync(outDir, { recursive: true });

async function main() {
  const browser = await chromium.launch({ channel: "msedge", headless: true });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 } });
  const base = "http://localhost:5173";

  await page.goto(base, { waitUntil: "networkidle" });
  await page.getByRole("heading", { name: "Iniciar sesión" }).waitFor();
  await page.screenshot({ path: path.join(outDir, "fig_oe3_01_login.png") });

  await page.getByLabel("Usuario").fill("admin");
  await page.getByLabel("Contraseña").fill("admindfl123");
  await page.getByRole("button", { name: "Ingresar" }).click();
  await page.getByText("¿Cómo funciona?").waitFor();
  await page.getByText("caja_objetivo_h2").waitFor();
  await page.screenshot({ path: path.join(outDir, "fig_oe3_02_inicio.png") });

  const nav = page.locator("aside nav button");

  await nav.filter({ hasText: "Cargar semana" }).click();
  await page.getByRole("heading", { name: "Cargar semana" }).waitFor();
  await page.getByText("versión 1").first().waitFor();
  await page.waitForTimeout(500);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_03_carga.png") });

  await nav.filter({ hasText: "Predecir caja" }).click();
  await page.getByRole("heading", { name: "Predecir caja" }).waitFor();
  await page
    .locator("section")
    .filter({ hasText: "Historial de predicciones" })
    .locator("article")
    .first()
    .waitFor();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_04_prediccion.png") });

  await nav.filter({ hasText: "Planes" }).click();
  await page.getByRole("heading", { name: "Plan de compras" }).waitFor();
  await page
    .locator("section")
    .filter({ hasText: "Historial de planes" })
    .locator("tbody tr")
    .first()
    .waitFor();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_05_planes.png") });

  const viewButtons = page.getByRole("button", { name: "Abrir" });
  if (await viewButtons.count()) {
    await viewButtons.first().click();
    await page.getByText("Plan de la semana objetivo").waitFor();
    await page.waitForTimeout(700);
    await page.screenshot({ path: path.join(outDir, "fig_oe3_06_plan_detalle.png") });
  }

  await nav.filter({ hasText: "Usuarios" }).click();
  await page.getByRole("heading", { name: "Usuarios y roles" }).waitFor();
  await page.locator("table tbody tr").first().waitFor();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_07_usuarios.png") });

  await nav.filter({ hasText: "Modelos" }).click();
  await page.getByRole("heading", { name: "Versiones del modelo" }).waitFor();
  await page.locator("table tbody tr").first().waitFor();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_08_modelos.png") });

  await nav.filter({ hasText: "Auditoría" }).click();
  await page.getByRole("heading", { name: "Auditoría" }).waitFor();
  await page.locator("table tbody tr").first().waitFor();
  await page.waitForTimeout(300);
  await page.screenshot({ path: path.join(outDir, "fig_oe3_09_auditoria.png") });

  await browser.close();
}

main().catch((error) => {
  console.error(error);
  process.exit(1);
});
