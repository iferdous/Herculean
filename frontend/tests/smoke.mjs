import assert from "node:assert/strict";
import { mkdir } from "node:fs/promises";
import { join } from "node:path";
import { chromium } from "playwright";

const baseUrl = process.env.HERCULEAN_DEMO_URL ?? "http://127.0.0.1:5173/";
const staticDemo = process.env.HERCULEAN_DEMO_MODE === "static";
const screenshots = process.env.HERCULEAN_SCREENSHOTS;
const connection = staticDemo ? "Saved demo only" : "Live API: connected";
const savedNote = "Showing saved evaluation snapshot — live API not connected.";
const browser = await chromium.launch({ channel: process.env.HERCULEAN_BROWSER ?? "chrome" });
try {
  const desktop = await browser.newPage({ viewport: { width: 1420, height: 960 } });
  const apiRequests = [];
  desktop.on("request", (request) => {
    if (new URL(request.url()).pathname.startsWith("/api/")) apiRequests.push(request.url());
  });
  await desktop.goto(baseUrl);
  await desktop.getByRole("status").getByText(connection, { exact: true }).waitFor();
  await desktop.getByRole("region", { name: "Audit results" }).waitFor();
  await desktop.keyboard.press("Tab");
  await desktop.getByRole("link", { name: "Skip to content" }).press("Enter");
  assert.equal(await desktop.evaluate(() => document.activeElement.id), "main-content");
  await desktop.getByRole("heading", { name: "Operating cash flow changes sign" }).waitFor();
  await desktop.getByText("−$17,507", { exact: true }).waitFor();
  await desktop.getByText("+$17,819", { exact: true }).waitFor();
  await desktop.getByText("$35,326", { exact: true }).waitFor();
  await desktop.getByText("$1.50", { exact: true }).waitFor();

  const sharedCase = new URL(baseUrl);
  sharedCase.searchParams.set("case", "unknown-case");
  await desktop.goto(sharedCase.href);
  await desktop.getByRole("heading", { name: "Operating cash flow changes sign" }).waitFor();
  sharedCase.searchParams.set("case", "sample-mismatch");
  await desktop.goto(sharedCase.href);
  await desktop.getByRole("heading", { name: "Synthetic mismatch" }).waitFor();
  if (staticDemo) {
    assert.equal(await desktop.locator("#file").count(), 0);
  } else {
    await desktop.getByRole("button", { name: "Run audit" }).waitFor();
    const response = desktop.waitForResponse((item) =>
      item.url().endsWith("/api/audit") && item.request().method() === "POST");
    await desktop.getByRole("button", { name: "Run audit" }).click();
    assert.equal((await response).status(), 200);
    await desktop.getByRole("button", { name: "Show XML excerpt" }).click();
    await desktop.locator(".target-line").getByText(/1234000/).waitFor();
  }
  await desktop.getByText("1,234,000", { exact: true }).waitFor();
  await desktop.getByText("Mismatch", { exact: true }).click();
  await desktop.getByRole("cell", { name: "800,000" }).waitFor();
  if (screenshots) {
    await mkdir(screenshots, { recursive: true });
    await desktop.screenshot({ path: join(screenshots, "audit-desktop.png"), fullPage: true });
  }

  await desktop.getByRole("radio", { name: /NFiniTi/ }).check();
  await desktop.waitForURL((url) => url.searchParams.get("case") === "10k-aoix-20231031");
  await desktop.getByText("$35,326", { exact: true }).waitFor();
  const cashFlow = desktop.locator("details.calculation").filter({ hasText: "2022-11-01 to 2023-10-31" });
  await cashFlow.getByRole("cell", { name: "-17,663" }).waitFor();
  await cashFlow.locator("summary").press("Enter");
  assert.equal(await cashFlow.getAttribute("open"), null);
  await cashFlow.locator("summary").press("Enter");
  await cashFlow.getByRole("cell", { name: "-17,663" }).waitFor();
  if (screenshots) {
    await desktop.screenshot({ path: join(screenshots, "benchmark-audit.png"), fullPage: true });
  }
  await desktop.getByRole("radio", { name: /Apple/ }).check();
  await desktop.getByText("Within tolerance").waitFor();
  await desktop.getByText(/Parsed from original SEC 10-K.*0000320193-23-000106/).waitFor();
  await desktop.getByText(/unusable child .*CommitmentsAndContingencies/).waitFor();
  assert.match(await desktop.getByRole("link", { name: "View SEC filing" }).getAttribute("href"),
    /^https:\/\/www\.sec\.gov\/Archives\/edgar\/data\/320193\//);
  await desktop.getByRole("link", { name: "Use cases", exact: true }).click();
  await desktop.getByRole("heading", { name: "Filing QA use cases" }).waitFor();
  const unitCase = desktop.locator("#rtb-digital");
  await unitCase.getByText("15,000,000 shares", { exact: true }).waitFor();
  await unitCase.getByText("Needs review", { exact: true }).waitFor();
  await unitCase.getByText("Matches disclosure", { exact: true }).waitFor();
  assert.equal(await unitCase.getByRole("link", { name: "View SEC source" }).count(), 2);
  assert.equal(await desktop.getByText("Needs review", { exact: true }).count(), 3);
  assert.equal(await desktop.getByText("Matches disclosure", { exact: true }).count(), 3);
  if (screenshots) {
    await desktop.screenshot({ path: join(screenshots, "use-cases-desktop.png"), fullPage: true });
  }
  await desktop.getByRole("link", { name: "Benchmarks", exact: true }).click();
  await desktop.getByRole("heading", { name: "Why the calculation labels were missed" }).waitFor();
  await desktop.getByRole("cell", { name: "81", exact: true }).waitFor();
  await desktop.getByText("210,075", { exact: true }).waitFor();
  await desktop.getByText("1.83 s", { exact: true }).waitFor();
  if (staticDemo) {
    await desktop.getByText(savedNote, { exact: true }).waitFor();
    assert.deepEqual(apiRequests, []);
    sharedCase.searchParams.set("case", "10k-aoix-20231031");
    await desktop.goto(sharedCase.href);
    await desktop.getByText("$35,326", { exact: true }).waitFor();
  } else {
    await desktop.getByRole("link", { name: "Filing audit", exact: true }).click();
    await desktop.locator("#file").setInputFiles({
      name: "invalid.xml", mimeType: "application/xml", buffer: Buffer.from("<invalid"),
    });
    await desktop.getByRole("alert").getByText(/Invalid XML/).waitFor();

    const degraded = await browser.newPage({ viewport: { width: 320, height: 720 }, isMobile: true });
    const failures = [];
    degraded.on("console", (message) => {
      if (message.type() === "error" && message.text().startsWith("Audit API")) {
        failures.push(message.text());
      }
    });
    await degraded.route("**/api/eval", (route) => route.abort());
    await degraded.goto(new URL("#evaluation", baseUrl).href);
    await degraded.getByRole("status").getByText("Saved demo only", { exact: true }).waitFor();
    await degraded.getByText(savedNote, { exact: true }).waitFor();
    assert.equal(await degraded.evaluate(() => document.documentElement.scrollWidth), 320);
    assert.equal(await degraded.locator(".masthead nav").evaluate((nav) =>
      new Set([...nav.children].map((link) => link.getBoundingClientRect().y)).size), 1);
    assert.equal(failures.length, 1);
    assert.match(failures[0], /Audit API \/eval request failed/);
    await degraded.unroute("**/api/eval");
    await degraded.route("**/api/**", (route) => route.abort());
    await degraded.reload();
    await degraded.getByText(savedNote, { exact: true }).waitFor();
    assert.equal(failures.length, 4);
    if (screenshots) {
      await degraded.screenshot({ path: join(screenshots, "benchmarks-api-down.png") });
    }
  }

  const mobile = await browser.newPage({ viewport: { width: 390, height: 844 }, isMobile: true });
  await mobile.goto(baseUrl);
  await mobile.getByRole("status").getByText(connection, { exact: true }).waitFor();
  await mobile.getByRole("region", { name: "Audit results" }).waitFor();
  const picker = mobile.getByRole("combobox", { name: "Filing cases" });
  assert.equal(await picker.inputValue(), "10k-aoix-20231031");
  await picker.selectOption("0000950170-23-035122");
  await mobile.getByRole("heading", { name: "Microsoft · FY 2023" }).waitFor();
  await mobile.getByText(/Parsed from original SEC 10-K.*0000950170-23-035122/).waitFor();
  sharedCase.searchParams.set("case", "replay-msft-2023");
  await mobile.goto(sharedCase.href);
  assert.equal(await picker.inputValue(), "0000950170-23-035122");
  await picker.selectOption("10k-aoix-20231031");
  await mobile.getByText("$35,326", { exact: true }).waitFor();
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 390);
  if (screenshots) {
    await mobile.screenshot({ path: join(screenshots, "audit-mobile.png"), fullPage: true });
  }
  await mobile.goto(new URL("#use-cases", baseUrl).href);
  await mobile.getByRole("heading", { name: "Filing QA use cases" }).waitFor();
  assert.equal(await mobile.evaluate(() => document.documentElement.scrollWidth), 390);
  if (screenshots) {
    await mobile.screenshot({ path: join(screenshots, "use-cases-mobile.png"), fullPage: true });
  }
  console.log(`Desktop and mobile smoke checks passed (${connection}), including the public-source replays.`);
} finally {
  await browser.close();
}
