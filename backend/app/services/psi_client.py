"""Google PageSpeed Insights (Lighthouse, Strategy=mobile).

Eigener Timeout + 1 Retry. Bei jedem Fehler -> None (das Audit laeuft trotzdem
durch, Score stuetzt sich dann auf Heuristik). Key ist optional (niedrigere Quota).
"""

from __future__ import annotations

import httpx

PSI_URL = "https://www.googleapis.com/pagespeedonline/v5/runPagespeed"
_CATEGORIES = ["performance", "seo", "best-practices", "accessibility"]


def _safe_score(categories: dict, key: str) -> float | None:
    cat = categories.get(key)
    if not cat:
        return None
    score = cat.get("score")
    return float(score) if isinstance(score, (int, float)) else None


def _metric(audits: dict, key: str) -> float | None:
    a = audits.get(key)
    if not a:
        return None
    v = a.get("numericValue")
    return float(v) if isinstance(v, (int, float)) else None


def _parse(data: dict) -> dict:
    lh = data.get("lighthouseResult", {})
    categories = lh.get("categories", {})
    audits = lh.get("audits", {})
    return {
        "performance": _safe_score(categories, "performance"),
        "seo": _safe_score(categories, "seo"),
        "best_practices": _safe_score(categories, "best-practices"),
        "accessibility": _safe_score(categories, "accessibility"),
        "lcp_ms": _metric(audits, "largest-contentful-paint"),
        "cls": _metric(audits, "cumulative-layout-shift"),
        "tbt_ms": _metric(audits, "total-blocking-time"),
        "fcp_ms": _metric(audits, "first-contentful-paint"),
    }


async def fetch_psi(
    url: str, *, api_key: str = "", timeout: float = 20.0, strategy: str = "mobile"
) -> dict | None:
    params: dict = {"url": url, "strategy": strategy, "category": _CATEGORIES}
    if api_key:
        params["key"] = api_key

    last_exc: Exception | None = None
    for attempt in range(2):
        try:
            async with httpx.AsyncClient(timeout=timeout) as client:
                resp = await client.get(PSI_URL, params=params)
                resp.raise_for_status()
                return _parse(resp.json())
        except Exception as exc:  # noqa: BLE001 – bewusst tolerant, Audit darf nicht haengen
            last_exc = exc
            continue
    _ = last_exc
    return None
