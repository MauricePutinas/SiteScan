import { useState, type FormEvent } from "react";
import { useNavigate } from "react-router-dom";
import { createAudit } from "../api";

const STEPS = [
  { icon: "①", title: "Domain rein", text: "Keine Anmeldung, kein Setup." },
  { icon: "②", title: "Live-Crawl", text: "Ladezeit, Mobil-Screenshot, Conversion-Killer." },
  { icon: "③", title: "Score + Euro raus", text: "Was Ihre Seite jeden Monat kostet." },
];

export default function LandingView() {
  const [url, setUrl] = useState("");
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const navigate = useNavigate();

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!url.trim()) return;
    setBusy(true);
    setError("");
    try {
      const data = await createAudit(url.trim());
      if (data.status === "done" || data.cached) {
        navigate(`/r/${data.slug}`);
      } else {
        navigate(`/scan/${data.id}`, { state: { slug: data.slug } });
      }
    } catch (err) {
      setError(err instanceof Error ? err.message : "Etwas ist schiefgelaufen.");
      setBusy(false);
    }
  }

  return (
    <div className="max-w-3xl mx-auto px-5 pt-10 sm:pt-16 text-center">
      <div className="chip mx-auto mb-6 fade-up">
        <span style={{ width: 7, height: 7, borderRadius: 99, background: "#22d3ee" }} />
        Öffentliches Website-Audit · in 60 Sekunden
      </div>

      <h1
        className="font-extrabold tracking-tight leading-[1.05] fade-up"
        style={{ fontSize: "clamp(34px, 6.4vw, 60px)" }}
      >
        Was Ihre Website Sie <br />
        <span className="gradient-text">jeden Monat kostet.</span>
      </h1>
      <p className="text-dim mt-5 text-[16px] sm:text-[18px] max-w-xl mx-auto fade-up">
        Domain rein – Score, echter Handy-Screenshot mit rot markierten Schwachstellen und ein
        Euro-Betrag raus. Kein Fachchinesisch. Ein Score, ein Bild, eine Zahl.
      </p>

      <form onSubmit={submit} className="mt-8 flex flex-col sm:flex-row gap-3 fade-up">
        <input
          className="input-glow"
          placeholder="ihre-firma.de"
          value={url}
          onChange={(e) => setUrl(e.target.value)}
          autoFocus
          inputMode="url"
          aria-label="Domain"
        />
        <button className="btn-glow whitespace-nowrap" disabled={busy}>
          {busy ? "Starte…" : "Website roasten"}
        </button>
      </form>
      {error && <div className="text-[13px] mt-3" style={{ color: "#fca5a5" }}>{error}</div>}
      <div className="text-[12.5px] text-dim mt-3">
        Kostenlos · ohne Login · konservativ &amp; quellenbasiert gerechnet
      </div>

      <div className="grid grid-cols-1 sm:grid-cols-3 gap-3 mt-12">
        {STEPS.map((s) => (
          <div key={s.title} className="glass p-5 text-left fade-up" style={{ borderRadius: 16 }}>
            <div className="text-[20px] mb-1" style={{ color: "#67e8f9" }}>{s.icon}</div>
            <div className="font-semibold text-[15px]">{s.title}</div>
            <div className="text-[13px] text-dim mt-1">{s.text}</div>
          </div>
        ))}
      </div>
    </div>
  );
}
