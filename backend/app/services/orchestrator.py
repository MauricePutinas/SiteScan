"""Audit-Orchestrierung – die End-to-End-Pipeline eines Audits.

queued -> crawling -> measuring -> scoring -> done | failed
Inszenierte, ehrliche Schritt-Anzeige (echte Worker-Phasen). Harte Job-Timeouts,
Concurrency-Limit, sauberes „failed“ statt Haenger.
"""

from __future__ import annotations

import asyncio
import os

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..config import settings
from ..database import SessionLocal
from ..models import Audit, AuditResult, AuditStatus, utcnow
from . import browser as browser_mod
from .benchmark import get_active_profile
from .heuristics import evaluate_checks
from .jobs import bus, get_semaphore
from .loss import compute_loss
from .psi_client import fetch_psi
from .scoring import compute_score


async def _set_status(
    session: AsyncSession,
    audit: Audit,
    status: AuditStatus,
    message: str,
    progress: int,
) -> None:
    audit.status = status
    audit.stage_message = message
    audit.progress = progress
    await session.commit()
    bus.publish(
        audit.id,
        {"status": status.value, "stage_message": message, "progress": progress},
    )


async def _gather_facts(audit: Audit) -> tuple[dict, dict | None]:
    """Liefert (facts, psi). psi kann None sein (Graceful Degradation)."""
    screenshot_file = os.path.join(settings.screenshot_dir, f"{audit.slug}.png")

    if settings.mock_mode:
        facts = browser_mod.mock_facts(audit.domain)
        psi = facts.pop("_mock_psi", None)
        return facts, psi

    # Fakten + Screenshot
    if browser_mod.browser_manager.available and not settings.disable_browser:
        try:
            facts = await browser_mod.browser_manager.probe(
                audit.normalized_url,
                screenshot_path=screenshot_file,
                nav_timeout_ms=settings.nav_timeout_ms,
            )
        except Exception:  # noqa: BLE001 – auf HTTP-Fetch zurueckfallen
            facts = await browser_mod.probe_via_http(audit.normalized_url)
    else:
        facts = await browser_mod.probe_via_http(audit.normalized_url)

    # PageSpeed Insights (eigener Pfad, Fehler -> None)
    psi = await fetch_psi(
        audit.normalized_url,
        api_key=settings.pagespeed_api_key,
        timeout=settings.psi_timeout_seconds,
    )
    return facts, psi


async def _run_pipeline(session: AsyncSession, audit: Audit) -> None:
    await _set_status(session, audit, AuditStatus.crawling, "Mobile-Ansicht wird geladen…", 15)

    facts, psi = await asyncio.wait_for(
        _gather_facts(audit), timeout=settings.audit_timeout_seconds
    )

    await _set_status(
        session, audit, AuditStatus.measuring, "Ladezeit & Core Web Vitals werden gemessen…", 50
    )

    await _set_status(
        session, audit, AuditStatus.scoring, "Conversion-Killer werden gesucht…", 80
    )

    checks = evaluate_checks(facts)
    score = compute_score(psi, checks)

    profile = await get_active_profile(session)
    loss = compute_loss(
        score=score["total"],
        assumptions=profile.assumptions,
        version=profile.version,
    )

    has_shot = bool(facts.get("screenshot"))
    result = AuditResult(
        audit_id=audit.id,
        total_score=score["total"],
        subscores=score["subscores"],
        grade=score["grade"],
        checks=checks,
        psi_raw=psi,
        psi_available=score["psi_available"],
        screenshot_path=f"{audit.slug}.png" if has_shot else None,
        screenshot_width=browser_mod.VIEWPORT["width"],
        screenshot_height=browser_mod.VIEWPORT["height"],
        loss_eur_low=loss["eur_low"],
        loss_eur_mid=loss["eur_mid"],
        loss_eur_high=loss["eur_high"],
        loss_breakdown=loss,
        benchmark_version=loss["benchmark_version"],
    )
    session.add(result)
    audit.scoring_version = score["scoring_version"]
    audit.completed_at = utcnow()

    await _set_status(session, audit, AuditStatus.done, "Fertig.", 100)


async def run_audit(audit_id: str) -> None:
    """Hintergrund-Task: fuehrt ein Audit komplett aus. Faengt alles ab."""
    async with get_semaphore():
        async with SessionLocal() as session:
            audit = await session.scalar(select(Audit).where(Audit.id == audit_id))
            if audit is None:
                return
            try:
                await _run_pipeline(session, audit)
            except asyncio.TimeoutError:
                await _fail(session, audit, "Zeitüberschreitung – die Seite hat zu lange gebraucht.")
            except Exception as exc:  # noqa: BLE001
                await _fail(session, audit, f"Audit fehlgeschlagen: {type(exc).__name__}")


async def _fail(session: AsyncSession, audit: Audit, message: str) -> None:
    audit.error = message
    await _set_status(session, audit, AuditStatus.failed, message, 100)
