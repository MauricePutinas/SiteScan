import { test, expect } from "@playwright/test";

test("Audit-Flow: Domain eingeben -> Report mit Score, Verlust & Killern", async ({ page }) => {
  await page.goto("/");
  await expect(page.getByRole("heading", { name: /jeden Monat kostet/i })).toBeVisible();

  await page.getByLabel("Domain").fill("example.com");
  await page.getByRole("button", { name: "Website roasten" }).click();

  // SPA navigiert ueber /scan/:id automatisch zum Report /r/:slug
  await page.waitForURL(/\/r\//, { timeout: 110_000 });

  await expect(page.getByText("von 100")).toBeVisible();
  await expect(page.getByText("Geschätzter Umsatzverlust / Monat")).toBeVisible();
  await expect(page.getByRole("heading", { name: /Conversion-Killer/i })).toBeVisible();
  await expect(page.getByText("So rechnen wir – transparent")).toBeVisible();

  // Wettbewerbsvergleich + Lead-CTA sind vorhanden
  await expect(page.getByRole("heading", { name: /Wettbewerber vergleichen/i })).toBeVisible();
  await expect(page.getByPlaceholder("ihre@firma.de")).toBeVisible();
});

test("Methodik-Seite erklaert die Berechnung mit Quellen", async ({ page }) => {
  await page.goto("/methodik");
  await expect(page.getByRole("heading", { name: /So rechnen wir/i })).toBeVisible();
  await expect(page.getByText(/Besucher × rückgewinnbare Conversion × Auftragswert/)).toBeVisible();
});

test("Unbekannte Route zeigt 404", async ({ page }) => {
  await page.goto("/gibt-es-nicht");
  await expect(page.getByText("404")).toBeVisible();
});
