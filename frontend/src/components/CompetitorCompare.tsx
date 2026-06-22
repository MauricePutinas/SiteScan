import { useState, type FormEvent } from "react";
import { runAuditToReport } from "../api";
import type { Report } from "../types";
import { scoreColor } from "./ScoreRing";
import { formatEur } from "../lib/loss";

interface Props {
  yourDomain: string;
  yourScore: number;
  yourLossMid: number;
}

function MiniCol({ domain, score, loss, winner }: { domain: string; score: number; loss: number; winner: boolean }) {
  const color = scoreColor(score);
  return (
    <div
      className="flex-1 text-center p-4 rounded-2xl"
      style={{
        background: winner ? "rgba(34,197,94,0.08)" : "rgba(255,255,255,0.03)",
        border: `1px solid ${winner ? "rgba(34,197,94,0.35)" : "rgba(255,255,255,0.08)"}`,
      }}
    >
      <div className="text-[13px] text-dim truncate" title={domain}>{domain}</div>
      <div className="font-mono font-bold leading-none my-2" style={{ fontSize: 40, color }}>{score}</div>
      <div className="text-[12px] text-dim">~{formatEur(loss)}/Mon verschenkt</div>
      {winner && <div className="badge badge-ok mt-2 inline-block" style={{ textTransform: "none" }}>besser</div>}
    </div>
  );
}

export default function CompetitorCompare({ yourDomain, yourScore, yourLossMid }: Props) {
  const [domain, setDomain] = useState("");
  const [busy, setBusy] = useState(false);
  const [stage, setStage] = useState("");
  const [error, setError] = useState("");
  const [result, setResult] = useState<Report | null>(null);

  async function submit(e: FormEvent) {
    e.preventDefault();
    if (!domain.trim()) return;
    setBusy(true);
    setError("");
    setResult(null);
    try {
      const rep = await runAuditToReport(domain.trim(), (s) => setStage(s.stage_message));
      setResult(rep);
    } catch (err) {
      setError(err instanceof Error ? err.message : "Vergleich fehlgeschlagen.");
    } finally {
      setBusy(false);
      setStage("");
    }
  }

  return (
    <div className="glass p-5" style={{ borderRadius: 18 }}>
      <h3 className="text-[16px] font-semibold mb-1">Mit Wettbewerber vergleichen</h3>
      <p className="text-[13px] text-dim mb-4">
        Wie schneidet die Konkurrenz ab? Domain eingeben – wir scannen sie live und stellen sie daneben.
      </p>
      <form onSubmit={submit} className="flex flex-col sm:flex-row gap-3 mb-4">
        <input
          className="input-glow"
          placeholder="konkurrent.de"
          value={domain}
          onChange={(e) => setDomain(e.target.value)}
          inputMode="url"
          aria-label="Wettbewerber-Domain"
        />
        <button className="btn-ghost whitespace-nowrap" disabled={busy}>
          {busy ? "Scanne…" : "Vergleichen"}
        </button>
      </form>

      {busy && <div className="text-[13px] text-dim">{stage || "Wettbewerber wird gescannt…"}</div>}
      {error && <div className="text-[13px]" style={{ color: "#fca5a5" }}>{error}</div>}

      {result && (
        <div className="flex gap-3 mt-2">
          <MiniCol
            domain={yourDomain}
            score={yourScore}
            loss={yourLossMid}
            winner={yourScore >= result.total_score}
          />
          <div className="self-center text-[13px] text-dim font-semibold">vs</div>
          <MiniCol
            domain={result.domain}
            score={result.total_score}
            loss={result.loss.eur_mid}
            winner={result.total_score > yourScore}
          />
        </div>
      )}
    </div>
  );
}
