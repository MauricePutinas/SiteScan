import { useState } from "react";
import type { Check } from "../types";

const SEV_RANK: Record<string, number> = { high: 0, medium: 1, low: 2 };
const SEV_LABEL: Record<string, string> = { high: "kritisch", medium: "mittel", low: "gering" };

function Row({ c }: { c: Check }) {
  return (
    <div
      className="glass p-4 fade-up"
      style={{ borderRadius: 16, borderColor: c.passed ? undefined : "rgba(239,68,68,0.22)" }}
    >
      <div className="flex items-start justify-between gap-3">
        <div className="flex items-center gap-2.5">
          <span
            style={{
              width: 9,
              height: 9,
              borderRadius: 99,
              background: c.passed ? "#22c55e" : "#ef4444",
              boxShadow: `0 0 10px ${c.passed ? "#22c55e" : "#ef4444"}`,
              flexShrink: 0,
            }}
          />
          <span className="font-semibold text-[15px]">{c.label_de}</span>
        </div>
        <span className={`badge ${c.passed ? "badge-ok" : `badge-${c.severity}`}`}>
          {c.passed ? "ok" : SEV_LABEL[c.severity]}
        </span>
      </div>
      {c.evidence && <div className="text-[13.5px] text-dim mt-2 leading-relaxed">{c.evidence}</div>}
      {!c.passed && c.fix_hint && (
        <div
          className="text-[13px] mt-2 pl-3"
          style={{ borderLeft: "2px solid rgba(34,211,238,0.5)", color: "#a5f3fc" }}
        >
          Fix: {c.fix_hint}
        </div>
      )}
    </div>
  );
}

export default function KillerList({ checks }: { checks: Check[] }) {
  const [showPassed, setShowPassed] = useState(false);
  const failed = checks
    .filter((c) => !c.passed)
    .sort((a, b) => SEV_RANK[a.severity] - SEV_RANK[b.severity] || b.impact_points - a.impact_points);
  const passed = checks.filter((c) => c.passed);

  return (
    <div className="flex flex-col gap-3">
      <div className="flex items-center justify-between">
        <h3 className="text-[16px] font-semibold">
          Conversion-Killer{" "}
          <span className="text-dim font-normal">
            ({failed.length} gefunden)
          </span>
        </h3>
      </div>

      {failed.length === 0 && (
        <div className="glass p-4 text-[14px] text-dim" style={{ borderRadius: 16 }}>
          Keine kritischen Killer gefunden – stark.
        </div>
      )}

      {failed.map((c) => (
        <Row key={c.key} c={c} />
      ))}

      {passed.length > 0 && (
        <button className="btn-ghost self-start mt-1" onClick={() => setShowPassed((v) => !v)}>
          {showPassed ? "Bestandene ausblenden" : `${passed.length} bestandene Checks zeigen`}
        </button>
      )}
      {showPassed && passed.map((c) => <Row key={c.key} c={c} />)}
    </div>
  );
}
