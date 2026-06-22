import { useEffect, useState } from "react";
import { Link, useParams } from "react-router-dom";
import { getReport, reportCardUrl } from "../api";
import type { Report } from "../types";
import ScoreRing from "../components/ScoreRing";
import EuroCounter from "../components/EuroCounter";
import SubscoreBars from "../components/SubscoreBars";
import ScreenshotOverlay from "../components/ScreenshotOverlay";
import KillerList from "../components/KillerList";
import AssumptionsBox from "../components/AssumptionsBox";
import LeadCTA from "../components/LeadCTA";
import CompetitorCompare from "../components/CompetitorCompare";

export default function ReportView() {
  const { slug = "" } = useParams();
  const [report, setReport] = useState<Report | null>(null);
  const [error, setError] = useState("");
  const [copied, setCopied] = useState(false);

  useEffect(() => {
    let active = true;
    getReport(slug)
      .then((r) => active && setReport(r))
      .catch((e) => active && setError(e instanceof Error ? e.message : "Report nicht gefunden."));
    return () => {
      active = false;
    };
  }, [slug]);

  function share() {
    navigator.clipboard?.writeText(window.location.href).then(() => {
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    });
  }

  if (error) {
    return (
      <div className="max-w-lg mx-auto px-5 pt-20 text-center">
        <div className="glass p-7" style={{ borderRadius: 18 }}>
          <h2 className="text-[19px] font-semibold mb-2">Report nicht verfügbar</h2>
          <p className="text-dim text-[14px] mb-5">{error}</p>
          <Link to="/" className="btn-ghost inline-flex">Neues Audit starten</Link>
        </div>
      </div>
    );
  }

  if (!report) {
    return (
      <div className="max-w-lg mx-auto px-5 pt-24 text-center text-dim">
        <div className="spin-slow mx-auto" style={{ width: 40, height: 40, border: "3px solid rgba(34,211,238,0.2)", borderTopColor: "#22d3ee", borderRadius: 99 }} />
        <div className="mt-4 text-[14px]">Report wird geladen…</div>
      </div>
    );
  }

  return (
    <div className="max-w-5xl mx-auto px-5 pt-8 pb-4">
      <div className="flex items-center justify-between mb-5">
        <div className="flex items-center gap-2 text-[14px]">
          <span className="text-dim">Audit für</span>
          <span className="font-semibold">{report.domain}</span>
        </div>
        <div className="flex items-center gap-2">
          <a
            className="btn-ghost text-[13px] py-2 px-3.5"
            href={reportCardUrl(report.slug)}
            target="_blank"
            rel="noreferrer"
          >
            Share-Karte
          </a>
          <button className="btn-ghost text-[13px] py-2 px-3.5" onClick={share}>
            {copied ? "Link kopiert ✓" : "Teilen"}
          </button>
        </div>
      </div>

      {/* HERO */}
      <div className="glass-strong p-6 sm:p-8 fade-up" style={{ borderRadius: 24 }}>
        <div className="grid md:grid-cols-[auto,1fr] gap-8 items-center">
          <div className="mx-auto"><ScoreRing score={report.total_score} /></div>
          <div>
            <h1 className="text-[20px] sm:text-[24px] font-bold leading-snug mb-5">
              {report.headline}
            </h1>
            <EuroCounter
              target={report.loss.eur_mid}
              low={report.loss.eur_low}
              high={report.loss.eur_high}
            />
          </div>
        </div>
        <div className="mt-8 pt-6" style={{ borderTop: "1px solid rgba(255,255,255,0.07)" }}>
          <SubscoreBars subscores={report.subscores} />
        </div>
        {!report.psi_available && (
          <div className="text-[12px] text-dim mt-4">
            Hinweis: PageSpeed-Daten waren nicht verfügbar – der Score stützt sich auf die Heuristik-Checks.
          </div>
        )}
      </div>

      {/* SCREENSHOT + KILLER */}
      <div className="grid md:grid-cols-[auto,1fr] gap-6 mt-6 items-start">
        <div className="glass p-5 fade-up justify-self-center" style={{ borderRadius: 22 }}>
          <ScreenshotOverlay
            screenshotUrl={report.screenshot_url}
            width={report.screenshot_width}
            height={report.screenshot_height}
            checks={report.checks}
            domain={report.domain}
          />
        </div>
        <KillerList checks={report.checks} />
      </div>

      {/* ASSUMPTIONS */}
      <div className="mt-6">
        <AssumptionsBox loss={report.loss} />
      </div>

      {/* COMPETITOR COMPARE */}
      <div className="mt-6">
        <CompetitorCompare
          yourDomain={report.domain}
          yourScore={report.total_score}
          yourLossMid={report.loss.eur_mid}
        />
      </div>

      {/* LEAD CTA */}
      <div className="mt-6">
        <LeadCTA
          auditId={report.id}
          slug={report.slug}
          score={report.total_score}
          lossMidYear={report.loss.eur_mid * 12}
        />
      </div>

      <div className="text-center text-[12px] text-dim mt-6">
        Scoring-Version {report.scoring_version} · Benchmark {report.loss.benchmark_version}
      </div>
    </div>
  );
}
