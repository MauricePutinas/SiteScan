import { useEffect, useState } from "react";
import { Link } from "react-router-dom";
import { getMethodik } from "../api";
import type { Methodik } from "../types";

export default function MethodikView() {
  const [data, setData] = useState<Methodik | null>(null);

  useEffect(() => {
    getMethodik().then(setData).catch(() => undefined);
  }, []);

  return (
    <div className="max-w-2xl mx-auto px-5 pt-10 pb-6">
      <Link to="/" className="text-[13px] text-dim underline decoration-dotted">
        ← Zurück
      </Link>
      <h1 className="text-[26px] font-bold mt-4 mb-2">So rechnen wir – ohne Bullshit</h1>
      <p className="text-dim text-[15px] leading-relaxed mb-6">
        Der Euro-Betrag ist kein Bauchgefühl, sondern eine offengelegte, bewusst konservative
        Modellrechnung. Hier ist jede Annahme mit Quelle – damit die Zahl jeder kritischen Nachfrage
        standhält.
      </p>

      <div className="glass-strong p-5 mb-6" style={{ borderRadius: 18 }}>
        <div className="font-mono text-[14px] leading-relaxed" style={{ color: "#a5f3fc" }}>
          Verlust / Monat ={" "}
          <span style={{ color: "#e7ecf5" }}>
            Besucher × rückgewinnbare Conversion × Auftragswert
          </span>
        </div>
        <p className="text-[13px] text-dim mt-3">
          Die rückgewinnbare Conversion ist die Differenz zwischen Ihrer aus dem Score geschätzten
          heutigen Conversion und dem Branchen-Median – hart gedeckelt, damit keine Fantasiebeträge
          entstehen. Besucherzahl und Auftragswert sind im Report frei anpassbar.
        </p>
      </div>

      <h2 className="text-[17px] font-semibold mb-3">Quellen &amp; Annahmen</h2>
      <div className="flex flex-col gap-3">
        {data?.sources.map((s) => (
          <div key={s.key} className="glass p-4" style={{ borderRadius: 14 }}>
            <div className="text-[14px]">{s.claim}</div>
            <div className="text-[12.5px] text-dim mt-1.5">
              {s.source}
              {s.url && (
                <>
                  {" · "}
                  <a href={s.url} target="_blank" rel="noreferrer" className="underline" style={{ color: "#67e8f9" }}>
                    Quelle
                  </a>
                </>
              )}
              {s.retrieved && <> · abgerufen {s.retrieved}</>}
            </div>
          </div>
        ))}
        {!data && <div className="text-dim text-[14px]">Lädt…</div>}
      </div>

      {data && (
        <div className="text-[12px] text-dim mt-6">
          Benchmark-Version {data.version}. Annahmen versioniert – ältere Reports bleiben reproduzierbar.
        </div>
      )}
    </div>
  );
}
