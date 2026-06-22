"""HTTP-API von SiteScan."""

from __future__ import annotations

import asyncio
import json
import os
import secrets
import uuid
from datetime import timedelta

from fastapi import APIRouter, Depends, HTTPException, Request
from fastapi.responses import HTMLResponse, Response, StreamingResponse
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from starlette.concurrency import run_in_threadpool

from ..config import settings
from ..database import get_session
from ..models import Audit, AuditResult, AuditStatus, Lead, utcnow
from ..schemas import (
    AuditCreate,
    AuditCreated,
    AuditStatusOut,
    LeadCreate,
    LeadCreated,
    MethodikOut,
    ReportOut,
)
from ..serializers import build_report
from ..services.benchmark import get_active_profile
from ..services.jobs import bus
from ..services.normalizer import InvalidURLError, SSRFError, normalize_and_validate
from ..services.orchestrator import run_audit
from ..services.pdf import build_report_pdf
from ..services.ratelimiter import rate_limiter
from ..services.sharecard import build_share_card

router = APIRouter(prefix="/api")

# Referenzen auf laufende Hintergrund-Tasks halten (sonst GC)
_bg_tasks: set[asyncio.Task] = set()

_TERMINAL = {AuditStatus.done.value, AuditStatus.failed.value}


def _client_ip(request: Request) -> str:
    fwd = request.headers.get("x-forwarded-for")
    if fwd:
        return fwd.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


async def _unique_slug(session: AsyncSession) -> str:
    for _ in range(10):
        slug = secrets.token_urlsafe(6).replace("_", "").replace("-", "")[:8].lower()
        if len(slug) < 6:
            slug = (slug + secrets.token_hex(3))[:8]
        exists = await session.scalar(select(Audit.id).where(Audit.slug == slug))
        if not exists:
            return slug
    return uuid.uuid4().hex[:10]


def _schedule(audit_id: str) -> None:
    task = asyncio.create_task(run_audit(audit_id))
    _bg_tasks.add(task)
    task.add_done_callback(_bg_tasks.discard)


@router.post("/audits", response_model=AuditCreated, status_code=202)
async def create_audit(
    payload: AuditCreate, request: Request, session: AsyncSession = Depends(get_session)
) -> AuditCreated:
    # 1) Normalisieren + SSRF-Schutz (DNS blockiert -> Threadpool)
    try:
        target = await run_in_threadpool(normalize_and_validate, payload.url)
    except SSRFError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
    except InvalidURLError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc

    # 2) Cache-Check (gleiche Domain < TTL & fertig -> 0 Kosten)
    cutoff = utcnow() - timedelta(hours=settings.cache_ttl_hours)
    cached = await session.scalar(
        select(Audit)
        .where(
            Audit.domain == target.domain,
            Audit.status == AuditStatus.done,
            Audit.created_at >= cutoff,
        )
        .order_by(Audit.created_at.desc())
    )
    if cached is not None:
        return AuditCreated(id=cached.id, slug=cached.slug, status=cached.status.value, cached=True)

    # 3) Rate-Limit (nur fuer echte, neue Audits)
    ip = _client_ip(request)
    ok, reason = rate_limiter.check(ip)
    if not ok:
        raise HTTPException(status_code=429, detail=reason)

    # 4) Laufendes Audit derselben Domain? -> Idempotenz, kein zweiter Job
    running = await session.scalar(
        select(Audit)
        .where(
            Audit.domain == target.domain,
            Audit.status.in_(
                [AuditStatus.queued, AuditStatus.crawling, AuditStatus.measuring, AuditStatus.scoring]
            ),
        )
        .order_by(Audit.created_at.desc())
    )
    if running is not None:
        rate_limiter.refund(ip)
        return AuditCreated(id=running.id, slug=running.slug, status=running.status.value, cached=False)

    # 5) Anlegen + Job einplanen
    audit = Audit(
        id=uuid.uuid4().hex,
        slug=await _unique_slug(session),
        input_url=target.input_url,
        normalized_url=target.normalized_url,
        domain=target.domain,
        status=AuditStatus.queued,
        stage_message="In Warteschlange…",
        progress=0,
        client_ip=ip,
    )
    session.add(audit)
    await session.commit()
    _schedule(audit.id)
    return AuditCreated(id=audit.id, slug=audit.slug, status=audit.status.value, cached=False)


@router.get("/audits/{audit_id}", response_model=AuditStatusOut)
async def get_audit_status(
    audit_id: str, session: AsyncSession = Depends(get_session)
) -> AuditStatusOut:
    audit = await session.scalar(select(Audit).where(Audit.id == audit_id))
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit nicht gefunden.")
    return AuditStatusOut(
        id=audit.id,
        slug=audit.slug,
        status=audit.status.value,
        stage_message=audit.stage_message,
        progress=audit.progress,
        error=audit.error,
    )


@router.get("/audits/{audit_id}/stream")
async def stream_audit(audit_id: str, session: AsyncSession = Depends(get_session)) -> StreamingResponse:
    audit = await session.scalar(select(Audit).where(Audit.id == audit_id))
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit nicht gefunden.")

    queue = bus.subscribe(audit_id)
    initial = {
        "status": audit.status.value,
        "stage_message": audit.stage_message,
        "progress": audit.progress,
    }

    async def event_gen():
        try:
            yield f"data: {json.dumps(initial)}\n\n"
            if initial["status"] in _TERMINAL:
                return
            while True:
                try:
                    event = await asyncio.wait_for(queue.get(), timeout=15)
                except asyncio.TimeoutError:
                    yield ": ping\n\n"
                    continue
                yield f"data: {json.dumps(event)}\n\n"
                if event.get("status") in _TERMINAL:
                    return
        finally:
            bus.unsubscribe(audit_id, queue)

    return StreamingResponse(
        event_gen(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no", "Connection": "keep-alive"},
    )


@router.get("/reports/{slug}", response_model=ReportOut)
async def get_report(slug: str, session: AsyncSession = Depends(get_session)) -> ReportOut:
    audit = await session.scalar(select(Audit).where(Audit.slug == slug))
    if audit is None:
        raise HTTPException(status_code=404, detail="Report nicht gefunden.")
    if audit.status != AuditStatus.done:
        raise HTTPException(status_code=409, detail=f"Audit noch nicht fertig ({audit.status.value}).")
    await session.refresh(audit, ["result"])
    if audit.result is None:
        raise HTTPException(status_code=409, detail="Ergebnis fehlt.")
    return ReportOut(**build_report(audit, audit.result))


async def _load_done(slug: str, session: AsyncSession) -> tuple[Audit, AuditResult]:
    audit = await session.scalar(select(Audit).where(Audit.slug == slug))
    if audit is None:
        raise HTTPException(status_code=404, detail="Report nicht gefunden.")
    if audit.status != AuditStatus.done:
        raise HTTPException(status_code=409, detail=f"Audit noch nicht fertig ({audit.status.value}).")
    await session.refresh(audit, ["result"])
    if audit.result is None:
        raise HTTPException(status_code=409, detail="Ergebnis fehlt.")
    return audit, audit.result


@router.get("/reports/{slug}/pdf")
async def get_report_pdf(slug: str, session: AsyncSession = Depends(get_session)) -> Response:
    audit, result = await _load_done(slug, session)
    report = build_report(audit, result)
    shot = (
        os.path.join(settings.screenshot_dir, result.screenshot_path)
        if result.screenshot_path
        else None
    )
    pdf = await run_in_threadpool(build_report_pdf, report, shot)
    safe = audit.domain.replace("/", "_")
    return Response(
        content=pdf,
        media_type="application/pdf",
        headers={"Content-Disposition": f'inline; filename="sitescan-{safe}.pdf"'},
    )


@router.get("/reports/{slug}/card.png")
async def get_report_card(slug: str, session: AsyncSession = Depends(get_session)) -> Response:
    audit, result = await _load_done(slug, session)
    report = build_report(audit, result)
    png = await run_in_threadpool(build_share_card, report)
    return Response(content=png, media_type="image/png", headers={"Cache-Control": "public, max-age=3600"})


@router.post("/leads", response_model=LeadCreated, status_code=201)
async def create_lead(payload: LeadCreate, session: AsyncSession = Depends(get_session)) -> LeadCreated:
    audit = await session.scalar(select(Audit).where(Audit.id == payload.audit_id))
    if audit is None:
        raise HTTPException(status_code=404, detail="Audit nicht gefunden.")
    lead = Lead(
        audit_id=payload.audit_id,
        email=str(payload.email),
        company=payload.company,
        message=payload.message,
        source=payload.source,
        consent=payload.consent,
    )
    session.add(lead)
    await session.commit()
    await session.refresh(lead)
    return LeadCreated(ok=True, id=lead.id)


@router.get("/methodik", response_model=MethodikOut)
async def get_methodik(session: AsyncSession = Depends(get_session)) -> MethodikOut:
    profile = await get_active_profile(session)
    return MethodikOut(version=profile.version, assumptions=profile.assumptions, sources=profile.sources)


# --------------------------------------------------------------------------- #
# Oeffentliche Share-Seite mit OG-Tags (Rich-Link-Preview) – ausserhalb /api
# --------------------------------------------------------------------------- #
public_router = APIRouter()


@public_router.get("/share/{slug}", response_class=HTMLResponse)
async def share_page(slug: str, session: AsyncSession = Depends(get_session)) -> HTMLResponse:
    audit, result = await _load_done(slug, session)
    report = build_report(audit, result)
    pub = settings.public_base_url.rstrip("/") if settings.public_base_url else ""
    card = f"{pub}/api/reports/{slug}/card.png"
    report_url = f"{pub}/r/{slug}" if pub else f"/r/{slug}"
    eur = f"{report['loss']['eur_mid']:,}".replace(",", ".")
    title = f"{report['total_score']}/100 – {audit.domain} | SiteScan"
    desc = f"Geschätzter Verlust ~{eur} €/Monat. Teste deine Website in 60 Sekunden – kostenlos."
    html = f"""<!doctype html>
<html lang="de"><head>
<meta charset="utf-8"/>
<meta name="viewport" content="width=device-width, initial-scale=1"/>
<title>{title}</title>
<meta name="description" content="{desc}"/>
<meta property="og:type" content="website"/>
<meta property="og:title" content="{title}"/>
<meta property="og:description" content="{desc}"/>
<meta property="og:image" content="{card}"/>
<meta property="og:url" content="{report_url}"/>
<meta name="twitter:card" content="summary_large_image"/>
<meta name="twitter:title" content="{title}"/>
<meta name="twitter:description" content="{desc}"/>
<meta name="twitter:image" content="{card}"/>
<meta http-equiv="refresh" content="0; url={report_url}"/>
</head><body style="background:#06080f;color:#e7ecf5;font-family:sans-serif;text-align:center;padding:40px">
<p>SiteScan-Report für <b>{audit.domain}</b> wird geladen…</p>
<p><a href="{report_url}" style="color:#22d3ee">Zum Report</a></p>
</body></html>"""
    return HTMLResponse(html)
