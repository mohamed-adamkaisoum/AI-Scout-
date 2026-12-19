import { test, expect } from "@playwright/test";
test.use({
  channel: process.env.CHANNEL || "chrome",
  baseURL: "http://127.0.0.1:5173",
});
test("Radar, favoris, rapport et comparaison", async ({ page }) => {
  await page.goto("/");
  await page.getByRole("searchbox").fill("Mokio");
  await expect(page.locator(".row")).toHaveCount(1);
  await page.getByLabel("Favori Jorthy Mokio").click();
  await page.reload();
  await page.getByText("Favoris").click();
  await expect(page.locator(".row")).toHaveCount(1);
  await page.getByText("Rapport de scouting").click();
  await expect(page.getByText("Contributions au score")).toBeVisible();
  await page.keyboard.press("Escape");
  await page.getByText("Comparer", { exact: true }).click();
  await expect(page.locator("select")).toHaveCount(2);
  await page.getByText("Simulation").click();
  await page.getByText("Simuler").click();
  await expect(page.getByText("Contributions au score")).toBeVisible();
});
test("Analyses et export", async ({ page }) => {
  await page.goto("/");
  for (const name of ["Pépites", "Joueurs similaires", "Compatibilité club"]) {
    await page.getByText(name, { exact: true }).click();
    await expect(page.locator(".row").first()).toBeVisible();
  }
  const download = page.waitForEvent("download");
  await page.getByLabel("Exporter CSV").click();
  expect((await download).suggestedFilename()).toBe("AI-Scout.csv");
});
test("Navigation mobile", async ({ page }) => {
  await page.setViewportSize({ width: 375, height: 812 });
  await page.goto("/");
  await page.locator(".row").first().click();
  await expect(page.locator("dialog")).toBeVisible();
  await page.getByLabel("Fermer").click();
  expect(await page.evaluate(() => document.documentElement.scrollWidth)).toBe(
    375,
  );
  await page.getByLabel("Menu").click();
  await page.getByText("Favoris").click();
  await expect(page.locator("h1")).toHaveText("Favoris");
});
