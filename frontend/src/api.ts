import type { AuditCreated, AuditStatus, Methodik, Report } from "./types";

const BASE = "/api";

async function jsonOrThrow<T>(res: Response): Promise<T> {
  if (!res.ok) {
    let detail = `Fehler ${res.status}`;
    try {
      const body = await res.json();
      if (body?.detail) detail = body.detail;
    } catch {
      /* ignore */
    }
    throw new Error(detail);
  }
  return res.json() as Promise<T>;
}

export async function createAudit(url: string): Promise<AuditCreated> {
  const res = await fetch(`${BASE}/audits`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ url }),
  });
  return jsonOrThrow<AuditCreated>(res);
}

export async function getStatus(id: string): Promise<AuditStatus> {
  return jsonOrThrow<AuditStatus>(await fetch(`${BASE}/audits/${id}`));
}

export function streamUrl(id: string): string {
  return `${BASE}/audits/${id}/stream`;
}

export async function getReport(slug: string): Promise<Report> {
  return jsonOrThrow<Report>(await fetch(`${BASE}/reports/${slug}`));
}

export async function getMethodik(): Promise<Methodik> {
  return jsonOrThrow<Methodik>(await fetch(`${BASE}/methodik`));
}

export const reportPdfUrl = (slug: string): string => `${BASE}/reports/${slug}/pdf`;
export const reportCardUrl = (slug: string): string => `${BASE}/reports/${slug}/card.png`;

const sleep = (ms: number) => new Promise((r) => setTimeout(r, ms));

/** Erzeugt ein Audit und pollt bis zum fertigen Report (fuer den Wettbewerbsvergleich). */
export async function runAuditToReport(
  url: string,
  onStatus?: (s: AuditStatus) => void,
): Promise<Report> {
  const created = await createAudit(url);
  if (created.status === "done" || created.cached) return getReport(created.slug);
  for (let i = 0; i < 150; i++) {
    const s = await getStatus(created.id);
    onStatus?.(s);
    if (s.status === "done") return getReport(created.slug);
    if (s.status === "failed") throw new Error(s.error || "Audit fehlgeschlagen.");
    await sleep(1200);
  }
  throw new Error("Zeitüberschreitung.");
}

export async function postLead(payload: {
  audit_id: string;
  email: string;
  company?: string;
  message?: string;
  source?: string;
  consent: boolean;
}): Promise<{ ok: boolean; id: number }> {
  const res = await fetch(`${BASE}/leads`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(payload),
  });
  return jsonOrThrow(res);
}
