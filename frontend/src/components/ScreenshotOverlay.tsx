import type { Check } from "../types";

interface Props {
  screenshotUrl: string | null;
  width: number;
  height: number;
  checks: Check[];
  domain: string;
  displayWidth?: number;
}

export default function ScreenshotOverlay({
  screenshotUrl,
  width,
  height,
  checks,
  domain,
  displayWidth = 300,
}: Props) {
  const scale = displayWidth / width;
  const displayHeight = height * scale;
  const killers = checks.filter((c) => !c.passed && c.overlay_box);

  return (
    <div className="flex flex-col items-center">
      <div
        className="relative rounded-[26px] overflow-hidden"
        style={{
          width: displayWidth,
          height: displayHeight,
          border: "6px solid rgba(255,255,255,0.1)",
          boxShadow: "0 30px 80px -30px rgba(0,0,0,0.8), 0 0 0 1px rgba(255,255,255,0.06)",
          background: "#0b1020",
        }}
      >
        {screenshotUrl ? (
          <img
            src={screenshotUrl}
            alt={`Mobil-Screenshot von ${domain}`}
            style={{ width: displayWidth, height: displayHeight, objectFit: "cover", objectPosition: "top" }}
            draggable={false}
          />
        ) : (
          <div
            className="w-full h-full flex flex-col items-center justify-center text-center px-4"
            style={{
              background:
                "radial-gradient(120% 80% at 50% 0%, rgba(34,211,238,0.12), transparent 60%), #0b1020",
            }}
          >
            <div className="text-[15px] font-semibold" style={{ color: "#cbd5e1" }}>
              {domain}
            </div>
            <div className="text-[12px] text-dim mt-2 max-w-[220px]">
              Live-Screenshot erscheint mit aktiviertem Browser-Modul (Chromium).
            </div>
          </div>
        )}

        {killers.map((c) => {
          const b = c.overlay_box!;
          return (
            <div
              key={c.key}
              className="killer-box"
              style={{
                left: b.x * scale,
                top: b.y * scale,
                width: b.w * scale,
                height: b.h * scale,
              }}
            >
              <span className="killer-tag">{c.label_de}</span>
            </div>
          );
        })}
      </div>
      {killers.length > 0 && (
        <div className="text-[12px] text-dim mt-3">
          {killers.length} markierte Schwachstelle{killers.length === 1 ? "" : "n"} im sichtbaren Bereich
        </div>
      )}
    </div>
  );
}
