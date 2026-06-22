"""Scoring-Engine – deterministisch & versioniert.

Kombiniert PageSpeed-Insights-Kategorien (mobile) mit den Heuristik-Checks zu
einem 0–100-Gesamtscore plus vier Subscores. Bei PSI-Ausfall laeuft das Audit
weiter (Graceful Degradation): performance/mobile fallen auf neutrale Defaults,
der Score stuetzt sich auf Heuristik – `psi_available=False` wird ausgewiesen.
"""

from __future__ import annotations

from collections import defaultdict

SCORING_VERSION = "1.0.0"

WEIGHTS = {
    "performance": 0.30,
    "mobile": 0.20,
    "conversion": 0.30,
    "trust": 0.20,
}

# neutrale Defaults, wenn PSI nicht verfuegbar ist (nie geschoent, eher konservativ)
DEFAULT_PERFORMANCE = 55.0
DEFAULT_MOBILE = 62.0
DEFAULT_TRUST = 82.0


def _grade(total: int) -> str:
    if total >= 90:
        return "A"
    if total >= 80:
        return "B"
    if total >= 70:
        return "C"
    if total >= 60:
        return "D"
    if total >= 50:
        return "E"
    return "F"


def compute_score(psi: dict | None, checks: list[dict]) -> dict:
    """psi: {performance, seo, best_practices, accessibility} je 0..1 oder None."""
    penalties: dict[str, int] = defaultdict(int)
    for c in checks:
        if not c["passed"]:
            penalties[c["category"]] += int(c["impact_points"])

    psi_available = psi is not None
    perf = psi.get("performance") if psi else None
    seo = psi.get("seo") if psi else None
    bp = psi.get("best_practices") if psi else None

    base = {
        "performance": perf * 100 if perf is not None else DEFAULT_PERFORMANCE,
        "mobile": perf * 100 if perf is not None else DEFAULT_MOBILE,
        "conversion": 100.0,
        "trust": (
            ((seo or 0) + (bp or 0)) / 2 * 100
            if (seo is not None or bp is not None)
            else DEFAULT_TRUST
        ),
    }

    subscores: dict[str, int] = {}
    for cat, b in base.items():
        val = b - penalties.get(cat, 0)
        subscores[cat] = int(max(0, min(100, round(val))))

    total = round(sum(subscores[c] * w for c, w in WEIGHTS.items()))
    total = int(max(0, min(100, total)))

    return {
        "total": total,
        "subscores": subscores,
        "grade": _grade(total),
        "psi_available": psi_available,
        "scoring_version": SCORING_VERSION,
    }
