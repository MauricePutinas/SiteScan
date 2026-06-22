import { useState, type FormEvent } from "react";
import { postLead, reportPdfUrl } from "../api";
import { formatEur } from "../lib/loss";

interface Props {
  auditId: string;
  slug: string;
  score: number;
  lossMidYear: number;
}

export default function LeadCTA({ auditId, slug, score, lossMidYear }: Props) {
  const [email, setEmail] = useState("");
  const [consent, setConsent] = useState(false);
  const [state, setState] = useState<"idle" | "sending" | "done" | "error">("idle");
  const [error, setError] = useState("");

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!consent) {
      setError("Bitte der Kontaktaufnahme zustimmen.");
      return;
    }
    setState("sending");
    setError("");
    try {
      await postLead({ audit_id: auditId, email, consent, source: "report" });
      setState("done");
    } catch (err) {
      setState("error");
      setError(err instanceof Error ? err.message : "Fehler beim Senden.");
    }
  }

  return (
    <div
      className="glass-strong p-6 sm:p-8"
      style={{ borderRadius: 22, borderColor: "rgba(34,211,238,0.25)" }}
    >
      <div className="text-[15px] sm:text-[17px] font-semibold leading-snug mb-2">
        {score}/100 kostet geschätzt{" "}
        <span style={{ color: "#fb7185" }}>{formatEur(lossMidYear)} im Jahr</span>.
        <br className="hidden sm:block" /> Das beheben wir zum Festpreis – oft amortisiert in unter einem Monat.
      </div>
      <p className="text-[13.5px] text-dim mb-5">
        Festpreis-Redesign (MeisterSeiten): schnell, mobil, conversion-stark – 1.490–5.900 €. Tragen Sie
        Ihre E-Mail ein, wir schicken den vollständigen Report + ein konkretes Angebot.
      </p>

      {state === "done" ? (
        <div
          className="rounded-xl p-4 text-[14px]"
          style={{ background: "rgba(34,197,94,0.1)", border: "1px solid rgba(34,197,94,0.3)", color: "#bbf7d0" }}
        >
          <div>✓ Danke! Wir melden uns mit einem Festpreis-Angebot.</div>
          <a
            href={reportPdfUrl(slug)}
            target="_blank"
            rel="noreferrer"
            className="btn-glow mt-3 inline-flex"
            style={{ fontSize: 14, padding: "12px 20px" }}
          >
            📄 Vollständigen PDF-Report öffnen
          </a>
        </div>
      ) : (
        <form onSubmit={submit} className="flex flex-col gap-3">
          <div className="flex flex-col sm:flex-row gap-3">
            <input
              type="email"
              required
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="ihre@firma.de"
              className="input-glow"
            />
            <button type="submit" className="btn-glow whitespace-nowrap" disabled={state === "sending"}>
              {state === "sending" ? "Senden…" : "Angebot anfordern"}
            </button>
          </div>
          <label className="flex items-start gap-2 text-[12.5px] text-dim cursor-pointer">
            <input
              type="checkbox"
              checked={consent}
              onChange={(e) => setConsent(e.target.checked)}
              className="mt-0.5"
            />
            <span>
              Ich bin mit der Kontaktaufnahme per E-Mail einverstanden. Die Daten werden ausschließlich
              hierfür genutzt (DSGVO).
            </span>
          </label>
          {error && <div className="text-[12.5px]" style={{ color: "#fca5a5" }}>{error}</div>}
        </form>
      )}
    </div>
  );
}
