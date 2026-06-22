import { useEffect, useRef, useState } from "react";
import { formatEur } from "../lib/loss";

interface Props {
  target: number;
  low: number;
  high: number;
  durationMs?: number;
}

export default function EuroCounter({ target, low, high, durationMs = 1900 }: Props) {
  const [shown, setShown] = useState(0);
  const raf = useRef<number>();

  useEffect(() => {
    const start = performance.now();
    const tick = (now: number) => {
      const t = Math.min(1, (now - start) / durationMs);
      const eased = 1 - Math.pow(1 - t, 3);
      setShown(eased * target);
      if (t < 1) raf.current = requestAnimationFrame(tick);
    };
    raf.current = requestAnimationFrame(tick);
    return () => {
      if (raf.current) cancelAnimationFrame(raf.current);
    };
  }, [target, durationMs]);

  return (
    <div className="text-center">
      <div className="text-[13px] uppercase tracking-wider text-dim mb-1">
        Geschätzter Umsatzverlust / Monat
      </div>
      <div
        className="font-mono font-bold leading-none"
        style={{
          fontSize: "clamp(40px, 8vw, 66px)",
          color: "#fb7185",
          textShadow: "0 0 30px rgba(244,63,94,0.55)",
        }}
      >
        {formatEur(shown)}
      </div>
      <div className="text-[13px] text-dim mt-2">
        Spanne {formatEur(low)} – {formatEur(high)} · ≈ {formatEur(target * 12)} / Jahr
      </div>
    </div>
  );
}
