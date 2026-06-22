// Nimmt echte Screenshots + GIF-Frames der laufenden App auf (Playwright headless).
// Aufruf:  BASE=http://localhost:5247 OUT=<abs portfolio dir> node frontend/scripts/capture.mjs
import { chromium } from "@playwright/test";
import { mkdir } from "node:fs/promises";

const BASE = process.env.BASE || "http://localhost:5247";
const OUT = process.env.OUT || "./portfolio";
const DOMAIN = process.env.DOMAIN || "example.com";

await mkdir(OUT, { recursive: true });

const browser = await chromium.launch();
const ctx = await browser.newContext({
  viewport: { width: 1280, height: 860 },
  deviceScaleFactor: 1,
  colorScheme: "dark",
});
const page = await ctx.newPage();

// 1) Landing
await page.goto(`${BASE}/`, { waitUntil: "networkidle" });
await page.waitForSelector('input[aria-label="Domain"]');
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/01-landing.png` });
console.log("captured: 01-landing");

// 2) Audit starten -> Report
await page.getByLabel("Domain").fill(DOMAIN);
await page.getByRole("button", { name: "Website roasten" }).click();
await page.waitForURL(/\/r\//, { timeout: 90000 });
await page.waitForSelector("text=von 100");
const reportUrl = page.url();
await page.waitForTimeout(2600); // Animation ausklingen lassen
await page.screenshot({ path: `${OUT}/02-report-hero.png` });
console.log("captured: 02-report-hero");

// 3) Runterscrollen zu Screenshot-Overlay + Killer-Liste
await page.evaluate(() => window.scrollTo(0, 720));
await page.waitForTimeout(500);
await page.screenshot({ path: `${OUT}/03-report-killers.png` });
console.log("captured: 03-report-killers");

// 4) Methodik-Seite
await page.goto(`${BASE}/methodik`, { waitUntil: "networkidle" });
await page.waitForTimeout(400);
await page.screenshot({ path: `${OUT}/04-methodik.png` });
console.log("captured: 04-methodik");

// 5) GIF-Frames: Report frisch laden -> Animation ab 0 mitschneiden
await page.goto(reportUrl, { waitUntil: "domcontentloaded" });
await page.waitForSelector("text=von 100");
const hero = page.locator(".glass-strong").first();
const box = await hero.boundingBox();
const clip = {
  x: Math.max(0, Math.floor(box.x) - 8),
  y: Math.max(0, Math.floor(box.y) - 8),
  width: Math.min(1280, Math.ceil(box.width) + 16),
  height: Math.ceil(box.height) + 16,
};
const FRAMES = 18;
for (let i = 0; i < FRAMES; i++) {
  await page.screenshot({ path: `${OUT}/frame_${String(i).padStart(2, "0")}.png`, clip });
  await page.waitForTimeout(115);
}
console.log(`captured: ${FRAMES} GIF frames`);

await browser.close();
console.log("done");
