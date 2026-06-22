import { useEffect, useRef, useState } from "react";
import { useLocation, useNavigate, useParams } from "react-router-dom";
import { getStatus, streamUrl } from "../api";

const PHASES = [
  { key: "queued", label: "In Warteschlange" },
  { key: "crawling", label: "Mobile-Ansicht wird geladen" },
  { key: "measuring", label: "Ladezeit & Core Web Vitals" },
  { key: "scoring", label: "Conversion-Killer werden gesucht" },
  { key: "done", label: "Fertig" },
];
const RANK: Record<string, number> = { queued: 0, crawling: 1, measuring: 2, scoring: 3, done: 4, failed: 1 };

export default function ScanProgressView() {
  const { id = "" } = useParams();
  const location = useLocation();
  const navigate = useNavigate();
  const slugRef = useRef<string | undefined>((location.state as { slug?: string })?.slug);

  const [status, setStatus] = useState("queued");
  const [message, setMessage] = useState("In Warteschlange…");
  const [progress, setProgress] = useState(5);
  const [error, setError] = useState("");

  useEffect(() => {
    let es: EventSource | null = null;
    let poll: number | undefined;
    let closed = false;

    async function goReport() {
      if (!slugRef.current) {
        try {
          slugRef.current = (await getStatus(id)).slug;
        } catch {
          /* ignore */
        }
      }
      cleanup();
      if (slugRef.current) navigate(`/r/${slugRef.current}`);
    }

    function handle(data: { status?: string; stage_message?: string; progress?: number }) {
      if (closed) return;
      if (data.status) setStatus(data.status);
      if (data.stage_message) setMessage(data.stage_message);
      if (typeof data.progress === "number") setProgress(Math.max(5, data.progress));
      if (data.status === "done") void goReport();
      else if (data.status === "failed") {
        setError(data.stage_message || "Das Audit ist fehlgeschlagen.");
        cleanup();
      }
    }

    function startPolling() {
      if (poll) return;
      poll = window.setInterval(async () => {
        try {
          handle(await getStatus(id));
        } catch {
          /* ignore */
        }
      }, 1500);
    }

    function cleanup() {
      closed = true;
      if (es) es.close();
      if (poll) window.clearInterval(poll);
    }

    if (!slugRef.current) {
      getStatus(id).then((s) => (slugRef.current = s.slug)).catch(() => undefined);
    }

    try {
      es = new EventSource(streamUrl(id));
      es.onmessage = (e) => {
        try {
          handle(JSON.parse(e.data));
        } catch {
          /* ignore */
        }
      };
      es.onerror = () => {
        if (es) es.close();
        startPolling();
      };
    } catch {
      startPolling();
    }

    return cleanup;
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id]);

  const active = RANK[status] ?? 0;

  return (
    <div className="max-w-lg mx-auto px-5 pt-16 text-center">
      {!error ? (
        <>
          <div className="relative mx-auto" style={{ width: 120, height: 120 }}>
            <div
              className="absolute inset-0 rounded-full spin-slow"
              style={{
                border: "4px solid rgba(34,211,238,0.15)",
                borderTopColor: "#22d3ee",
                boxShadow: "0 0 40px -6px rgba(34,211,238,0.6)",
              }}
            />
            <div
              className="absolute inset-0 flex items-center justify-center font-mono font-bold"
              style={{ fontSize: 26, color: "#67e8f9" }}
            >
              {progress}%
            </div>
          </div>

          <h2 className="text-[20px] font-semibold mt-8">{message}</h2>
          <p className="text-dim text-[13.5px] mt-1">Wir prüfen Ihre Seite in Echtzeit…</p>

          <div className="glass mt-8 p-5 text-left" style={{ borderRadius: 18 }}>
            {PHASES.map((p, i) => {
              const isDone = i < active;
              const isActive = i === active;
              return (
                <div key={p.key} className="flex items-center gap-3 py-2">
                  <span
                    className="grid place-items-center"
                    style={{
                      width: 22,
                      height: 22,
                      borderRadius: 99,
                      fontSize: 12,
                      flexShrink: 0,
                      color: isDone ? "#06080f" : isActive ? "#67e8f9" : "#64748b",
                      background: isDone ? "#22c55e" : "transparent",
                      border: isActive ? "2px solid #22d3ee" : isDone ? "none" : "1px solid rgba(255,255,255,0.15)",
                    }}
                  >
                    {isDone ? "✓" : i + 1}
                  </span>
                  <span
                    className="text-[14px]"
                    style={{ color: isDone || isActive ? "#e7ecf5" : "#64748b", fontWeight: isActive ? 600 : 400 }}
                  >
                    {p.label}
                  </span>
                </div>
              );
            })}
          </div>
        </>
      ) : (
        <div className="glass p-7" style={{ borderRadius: 18 }}>
          <h2 className="text-[19px] font-semibold mb-2">Audit nicht möglich</h2>
          <p className="text-dim text-[14px] mb-5">{error}</p>
          <button className="btn-ghost" onClick={() => navigate("/")}>
            Zurück zur Startseite
          </button>
        </div>
      )}
    </div>
  );
}
