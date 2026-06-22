import { useEffect, useRef, useState } from "react";

export function scoreColor(score: number): string {
  if (score < 50) return "#ef4444";
  if (score < 70) return "#f59e0b";
  if (score < 90) return "#a3e635";
  return "#22c55e";
}

function gradeLabel(score: number): string {
  if (score < 50) return "kritisch";
  if (score < 70) return "Lücken";
  if (score < 90) return "solide";
  return "stark";
}

interface Props {
  score: number;
  size?: number;
  durationMs?: number;
}

export default function ScoreRing({ score, size = 240, durationMs = 1700 }: Props) {
  const [shown, setShown] = useState(0);
  const raf = useRef<number>();

  useEffect(() => {
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(Math.round(eased * score));
      if (t < 1) raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => {
      if (raf.current) cancelAnimationFrame(raf.current);
    };
  }, [score, durationMs]);

  const stroke = 16;
  const r = (size - stroke) / 2 - 6;
  const c = 2 * Math.PI * r;
  const offset = c * (1 - shown / 100);
  const color = scoreColor(score);

  return (
    <div style={{ width: size, height: size, position: "relative" }}>
      <svg width={size} height={size} style={{ transform: "rotate(-90deg)" }}>
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke="rgba(255,255,255,0.07)"
          strokeWidth={stroke}
        />
        <circle
          cx={size / 2}
          cy={size / 2}
          r={r}
          fill="none"
          stroke={color}
          strokeWidth={stroke}
          strokeLinecap="round"
          strokeDasharray={c}
          strokeDashoffset={offset}
          style={{
            transition: "stroke 0.4s ease",
            filter: `drop-shadow(0 0 14px ${color}aa)`,
          }}
        />
      </svg>
      <div
        style={{
          position: "absolute",
          inset: 0,
          display: "flex",
          flexDirection: "column",
          alignItems: "center",
          justifyContent: "center",
        }}
      >
        <div style={{ fontSize: size * 0.34, fontWeight: 800, lineHeight: 1, color }}>
          {shown}
        </div>
        <div style={{ fontSize: 13, color: "var(--text-dim)", marginTop: 2 }}>von 100</div>
        <div
          className="badge"
          style={{
            marginTop: 8,
            color,
            borderColor: `${color}66`,
            background: `${color}1f`,
            textTransform: "none",
          }}
        >
          {gradeLabel(score)}
        </div>
      </div>
    </div>
  );
}
