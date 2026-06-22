import { scoreColor } from "./ScoreRing";

const LABELS: Record<string, string> = {
  performance: "Performance",
  mobile: "Mobil",
  conversion: "Conversion",
  trust: "Vertrauen",
};
const ORDER = ["performance", "mobile", "conversion", "trust"];

export default function SubscoreBars({ subscores }: { subscores: Record<string, number> }) {
  return (
    <div className="flex flex-col gap-3">
      {ORDER.filter((k) => k in subscores).map((k) => {
        const v = subscores[k];
        const color = scoreColor(v);
        return (
          <div key={k}>
            <div className="flex justify-between text-[13px] mb-1.5">
              <span className="text-dim">{LABELS[k]}</span>
              <span style={{ color, fontWeight: 600 }}>{v}</span>
            </div>
            <div
              style={{
                height: 8,
                borderRadius: 999,
                background: "rgba(255,255,255,0.07)",
                overflow: "hidden",
              }}
            >
              <div
                style={{
                  height: "100%",
                  width: `${v}%`,
                  background: color,
                  borderRadius: 999,
                  boxShadow: `0 0 12px ${color}88`,
                  transition: "width 1.2s cubic-bezier(0.22,1,0.36,1)",
                }}
              />
            </div>
          </div>
        );
      })}
    </div>
  );
}
