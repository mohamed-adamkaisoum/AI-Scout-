import { test, expect } from "@playwright/test";
test.use({
  channel: process.env.CHANNEL || "chrome",
  baseURL: "http://127.0.0.1:5173",
});
test("Dernier club et saison de référence restent distincts", async ({
  page,
}) => {
  await page.goto("/");
  for (const [name, club] of [
    ["Endrick", "Olympique Lyon"],
    ["Carlos Espí", "Levante UD"],
  ]) {
    await page.getByRole("searchbox").fill(name);
    const row = page.locator(".row").first();
    await expect(row).toBeVisible();
    await page.getByText(/Club et transferts/).click();
    const info = page.locator(".profile details");
    await expect(info).toContainText("Saison analysée · " + club);
    const response = await page.request.get("/v1/scouting");
    const { profiles } = await response.json();
    const current = profiles.find(
      (p: { player_id: number }) =>
        p.player_id === (name === "Endrick" ? 971570 : 1063338),
    );
    await expect(row).toContainText(current.latest_club || club);
    await page.getByText(/Club et transferts/).click();
  }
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
