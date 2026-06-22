import type { Loss } from "../types";

export interface RecalcResult {
  low: number;
  mid: number;
  high: number;
  recoveredOrders: number;
}

/**
 * Live-Neuberechnung im Browser, wenn der GF Besucherzahl/Auftragswert anpasst.
 * Verlust = Besucher x rueckgewinnbare Conversion x Auftragswert.
 * uplift_cvr haengt nur am Score (fix) -> der Betrag skaliert linear.
 */
export function recalcLoss(loss: Loss, visitors: number, avgOrderValue: number): RecalcResult {
  const recoveredOrders = Math.max(0, loss.uplift_cvr * visitors);
  const mid = recoveredOrders * avgOrderValue;
  const band = loss.band_pct;
  return {
    low: Math.round(mid * (1 - band)),
    mid: Math.round(mid),
    high: Math.round(mid * (1 + band)),
    recoveredOrders,
  };
}

export function formatEur(value: number): string {
  return new Intl.NumberFormat("de-DE", {
    style: "currency",
    currency: "EUR",
    maximumFractionDigits: 0,
  }).format(value);
}

export function formatInt(value: number): string {
  return new Intl.NumberFormat("de-DE").format(Math.round(value));
}
