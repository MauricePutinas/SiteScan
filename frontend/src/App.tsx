import { Link, Route, Routes } from "react-router-dom";
import LandingView from "./views/LandingView";
import ScanProgressView from "./views/ScanProgressView";
import ReportView from "./views/ReportView";
import MethodikView from "./views/MethodikView";

function Header() {
  return (
    <header className="flex items-center justify-between max-w-5xl mx-auto px-5 pt-6 pb-2">
      <Link to="/" className="flex items-center gap-2.5 no-underline">
        <span
          className="grid place-items-center w-9 h-9 rounded-xl"
          style={{
            background: "linear-gradient(150deg, rgba(34,211,238,0.25), rgba(168,85,247,0.25))",
            border: "1px solid rgba(34,211,238,0.4)",
            boxShadow: "0 0 22px -4px rgba(34,211,238,0.6)",
          }}
        >
          <svg width="18" height="18" viewBox="0 0 24 24" fill="none" aria-hidden>
            <circle cx="11" cy="11" r="7" stroke="#67e8f9" strokeWidth="2" />
            <path d="M16.5 16.5L21 21" stroke="#f472b6" strokeWidth="2.4" strokeLinecap="round" />
          </svg>
        </span>
        <span className="text-[17px] font-bold tracking-tight" style={{ color: "#eaf2ff" }}>
          Site<span className="gradient-text">Scan</span>
        </span>
      </Link>
      <span className="chip hidden sm:inline-flex">
        <span style={{ width: 7, height: 7, borderRadius: 99, background: "#22c55e" }} />
        60-Sekunden-Audit · kostenlos
      </span>
    </header>
  );
}

function Footer() {
  return (
    <footer className="max-w-5xl mx-auto px-5 py-10 text-center text-[13px] text-dim">
      <div className="opacity-80">
        SiteScan · Maurice Putinas — KI &amp; Automatisierung ·{" "}
        <Link to="/methodik" className="underline decoration-dotted" style={{ color: "#94a3b8" }}>
          So rechnen wir
        </Link>
      </div>
      <div className="opacity-50 mt-1">
        Modellrechnung auf Basis offengelegter, konservativer Annahmen — kein garantierter Wert.
      </div>
    </footer>
  );
}

function NotFound() {
  return (
    <div className="max-w-lg mx-auto px-5 pt-20 text-center">
      <div className="glass p-8" style={{ borderRadius: 18 }}>
        <div className="text-[42px] font-extrabold gradient-text">404</div>
        <p className="text-dim text-[14px] mt-2 mb-5">Diese Seite gibt es nicht.</p>
        <Link to="/" className="btn-glow inline-flex">Zur Startseite</Link>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <>
      <div className="app-bg" />
      <Header />
      <main className="min-h-[70vh]">
        <Routes>
          <Route path="/" element={<LandingView />} />
          <Route path="/scan/:id" element={<ScanProgressView />} />
          <Route path="/r/:slug" element={<ReportView />} />
          <Route path="/methodik" element={<MethodikView />} />
          <Route path="*" element={<NotFound />} />
        </Routes>
      </main>
      <Footer />
    </>
  );
}
