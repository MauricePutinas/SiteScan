import { useState } from "react";
import { Link } from "react-router-dom";
import type { Loss } from "../types";
import { formatEur, formatInt, recalcLoss } from "../lib/loss";

function pct(v: number): string {
  return `${(v * 100).toFixed(2).replace(".", ",")} %`;
}

export default function AssumptionsBox({ loss }: { loss: Loss }) {
  const [visitors, setVisitors] = useState(loss.visitors_month);
  const [aov, setAov] = useState(loss.avg_order_value);
  const r = recalcLoss(loss, visitors, aov);

  const rows = [
    { label: "Besucher / Monat", value: formatInt(visitors), note: "Annahme – anpassbar" },
    { label: "Heutige Conversion (geschätzt)", value: pct(loss.current_cvr), note: "aus Score abgeleitet" },
    { label: "Erreichbare Conversion (Median)", value: pct(loss.achievable_cvr), note: "WordStream/Unbounce" },
    { label: "Rückgewinnbare Conversion", value: "+" + pct(loss.uplift_cvr), note: "gedeckelt" },
    { label: "Zusätzliche Anfragen / Monat", value: formatInt(r.recoveredOrders), note: "Besucher × Uplift" },
    { label: "Ø Auftrags-/Lead-Wert", value: formatEur(aov), note: "Annahme – anpassbar" },
  ];

  return (
    <div className="glass-strong p-5" style={{ borderRadius: 18 }}>
      <div className="flex items-center justify-between mb-1">
        <h3 className="text-[16px] font-semibold">So rechnen wir – transparent</h3>
        <Link to="/methodik" className="text-[12.5px] underline decoration-dotted" style={{ color: "#67e8f9" }}>
          Quellen
        </Link>
      </div>
      <p className="text-[13px] text-dim mb-4">
        Passen Sie Besucherzahl und Auftragswert an Ihre echten Zahlen an – der Betrag rechnet live nach.
      </p>

      <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mb-4">
        <label className="block">
          <span className="text-[12.5px] text-dim">Besucher / Monat: {formatInt(visitors)}</span>
          <input
            type="range"
            min={100}
            max={20000}
            step={100}
            value={visitors}
            onChange={(e) => setVisitors(Number(e.target.value))}
            className="w-full mt-2"
          />
        </label>
        <label className="block">
          <span className="text-[12.5px] text-dim">Ø Auftragswert: {formatEur(aov)}</span>
          <input
            type="range"
            min={50}
            max={5000}
            step={50}
            value={aov}
            onChange={(e) => setAov(Number(e.target.value))}
            className="w-full mt-2"
          />
        </label>
      </div>

      <div
        className="rounded-2xl p-4 mb-4 text-center"
        style={{ background: "rgba(244,63,94,0.08)", border: "1px solid rgba(244,63,94,0.25)" }}
      >
        <div className="text-[12.5px] text-dim">Mit Ihren Zahlen</div>
        <div className="font-mono font-bold" style={{ fontSize: 30, color: "#fb7185" }}>
          {formatEur(r.mid)} <span className="text-[14px] text-dim font-sans">/ Monat</span>
        </div>
        <div className="text-[12.5px] text-dim mt-1">
          Spanne {formatEur(r.low)} – {formatEur(r.high)}
        </div>
      </div>

      <div className="flex flex-col divide-y" style={{ borderColor: "rgba(255,255,255,0.06)" }}>
        {rows.map((row) => (
          <div key={row.label} className="flex items-center justify-between py-2 gap-3">
            <span className="text-[13.5px]">{row.label}</span>
            <div className="text-right">
              <div className="font-mono text-[14px]" style={{ color: "#e7ecf5" }}>
                {row.value}
              </div>
              <div className="text-[11px] text-dim">{row.note}</div>
            </div>
          </div>
        ))}
      </div>

      <p className="text-[11.5px] text-dim mt-4 leading-relaxed">{loss.disclaimer}</p>
    </div>
  );
}
