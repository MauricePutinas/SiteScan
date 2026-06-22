"""Serialisierung Audit+Result -> Report-JSON fuers Frontend."""

from __future__ import annotations

from .config import settings
from .models import Audit, AuditResult


def _fmt_eur(v: int) -> str:
    return f"{v:,}".replace(",", ".") + " €"


def _headline(score: int, loss_mid: int) -> str:
    eur = _fmt_eur(loss_mid)
    if score < 50:
        return f"{score}/100 – kritisch. Diese Website verschenkt geschätzt ~{eur}/Monat."
    if score < 70:
        return f"{score}/100 – mit Lücken. Geschätzt ~{eur}/Monat bleiben ungenutzt."
    if score < 90:
        return f"{score}/100 – solide, aber noch ~{eur}/Monat Potenzial liegen brach."
    return f"{score}/100 – stark. Nur noch ~{eur}/Monat Feinschliff-Potenzial."


def build_report(audit: Audit, result: AuditResult) -> dict:
    screenshot_url = None
    if result.screenshot_path:
        # Relativer Pfad -> laeuft im Dev ueber den Vite-Proxy, in Prod ueber gleichen Origin/CDN.
        # Optional absolut, wenn ASSET_BASE_URL gesetzt ist.
        base = settings.asset_base_url.rstrip("/") if settings.asset_base_url else ""
        screenshot_url = f"{base}/screenshots/{result.screenshot_path}"

    return {
        "id": audit.id,
        "slug": audit.slug,
        "input_url": audit.input_url,
        "normalized_url": audit.normalized_url,
        "domain": audit.domain,
        "status": audit.status.value,
        "scoring_version": audit.scoring_version,
        "created_at": audit.created_at.isoformat() if audit.created_at else "",
        "total_score": result.total_score,
        "grade": result.grade,
        "subscores": result.subscores,
        "checks": result.checks,
        "psi_available": result.psi_available,
        "screenshot_url": screenshot_url,
        "screenshot_width": result.screenshot_width,
        "screenshot_height": result.screenshot_height,
        "loss": result.loss_breakdown,
        "headline": _headline(result.total_score, result.loss_eur_mid),
        "share_url": f"/r/{audit.slug}",
    }
