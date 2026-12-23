import { chromium } from "playwright-core";
import assert from "node:assert/strict";
const b = await chromium.launch({ channel: "chrome", headless: true });
try {
  const page = await b.newPage({ viewport: { width: 1440, height: 1000 } });
  page.on("pageerror", (e) => console.error(e));
  page.setDefaultTimeout(9000);
  await page.goto("http://127.0.0.1:5173");
  await page.getByText("Connected", { exact: true }).waitFor();
  await page.evaluate(() => document.fonts.ready);
  const click = async (name) =>
    page.getByRole("button", { name, exact: true }).click();
  for (const [width, height] of [
    [1440, 1000],
    [390, 844],
  ]) {
    await page.setViewportSize({ width, height });
    await page.screenshot({
      path: "../.venv-rag/ui" + width + ".png",
      fullPage: true,
    });
    assert(
      await page.evaluate(
        () => document.documentElement.scrollWidth <= innerWidth,
      ),
    );
  }
  await click("More order details");
  assert.equal(await page.locator(".field:visible").count(), 15);
  await page.getByLabel("Restaurant rating").fill("4.4");
  await click("Quick questions");
  await click("How long will my order take?");
  await click("Load example");
  await click("More order details");
  if (process.argv.includes("--live")) {
    const req = page.waitForResponse((r) => r.url().endsWith("/api/agent"), {
      timeout: 242000,
    });
    await click("Ask assistant");
    const res = await req;
    console.log(res.status(), (await res.text()).slice(0, 450));
    assert.equal(res.status(), 200);
    await page.getByText("Saved to database", { exact: true }).waitFor();
    await page.locator("summary").click();
    await page.getByText("save_analysis", { exact: true }).waitFor();
    await page.screenshot({ path: "../.venv-rag/actual.png", fullPage: true });
    await page.reload();
    await click("History");
    await page.locator("dialog .row").first().click();
    await page.getByText("Saved to database", { exact: true }).waitFor();
  }
  console.log("PASS");
} finally {
  await b.close();
}
