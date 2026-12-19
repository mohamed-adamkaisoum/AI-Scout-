// Browser smoke test using a disposable recruiter on the local Docker stack.
import { execFileSync } from "node:child_process";
import { randomBytes } from "node:crypto";
import { chromium } from "playwright";
import assert from "node:assert/strict";
const url = process.argv[2] || "http://localhost:8080";
const username = "check_" + randomBytes(8).toString("hex");
const password = randomBytes(24).toString("hex");
function run(input) {
  execFileSync("docker", ["compose", "exec", "-T", "app", "python", "-"], {
    input,
  });
}
const browser = await chromium.launch({
  channel: process.env.CHANNEL || "chrome",
});
try {
  run(`from accounts import provision\nprovision("${username}","${password}")`);
  const page = await browser.newPage();
  page.setDefaultTimeout(12000);
  await page.goto(url);
  await page.getByLabel("Identifiant").fill(username);
  await page.getByLabel("Mot de passe").fill(password);
  await page.getByText("Se connecter").click();
  await page.locator(".row").first().waitFor();
  const button = page.locator(".row button[aria-pressed]").first();
  const saved = page.waitForResponse((r) => r.url().endsWith("/auth/favorite"));
  await button.click();
  assert.equal((await saved).status(), 200);
  await page.reload();
  await page.getByText("Favoris").click();
  await page.locator(".row").first().waitFor();
  assert.equal(await page.locator(".row").count(), 1);
  await page.getByText("Se déconnecter").click();
  await page.getByLabel("Identifiant").waitFor();
  assert.equal((await page.request.get(url + "/v1/players")).status(), 401);
  console.log("OK: login, saved favorite, reload, logout, denied API");
} finally {
  await browser.close();
  run(
    `from accounts import db\nwith db() as conn:\n    conn.execute("DELETE FROM recruiters WHERE username=%s", ("${username}",))`,
  );
}
