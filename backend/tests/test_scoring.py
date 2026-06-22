"""Scoring-Engine – Determinismus, Grenzen, Graceful Degradation."""

from __future__ import annotations

from app.services.heuristics import evaluate_checks
from app.services.scoring import compute_score

ALL_GOOD_FACTS = {
    "scheme_https": True,
    "ssl_valid": True,
    "has_viewport_meta": True,
    "has_h1": True,
    "has_favicon": True,
    "tel_links": 1,
    "mailto_links": 1,
    "has_form": True,
    "has_contact_link": True,
    "has_booking": True,
    "has_impressum": True,
    "has_social": True,
    "has_maps": True,
    "img_count": 6,
    "img_with_alt": 6,
    "title": "Musterfirma – Leistung & Standort",
    "boxes": {},
}
ALL_BAD_FACTS = {k: (False if isinstance(v, bool) else 0) for k, v in ALL_GOOD_FACTS.items()}
ALL_BAD_FACTS["boxes"] = {}
ALL_BAD_FACTS["title"] = ""

PERFECT_PSI = {"performance": 1.0, "seo": 1.0, "best_practices": 1.0, "accessibility": 1.0}
BAD_PSI = {"performance": 0.2, "seo": 0.4, "best_practices": 0.5, "accessibility": 0.5}


def test_perfect_site_scores_high():
    checks = evaluate_checks(ALL_GOOD_FACTS)
    score = compute_score(PERFECT_PSI, checks)
    assert score["total"] >= 95
    assert score["grade"] == "A"
    assert score["psi_available"] is True


def test_bad_site_scores_low():
    checks = evaluate_checks(ALL_BAD_FACTS)
    score = compute_score(BAD_PSI, checks)
    assert score["total"] <= 40
    assert score["grade"] in ("E", "F")


def test_deterministic():
    checks = evaluate_checks(ALL_BAD_FACTS)
    a = compute_score(BAD_PSI, checks)
    b = compute_score(BAD_PSI, checks)
    assert a == b


def test_psi_unavailable_still_scores():
    checks = evaluate_checks(ALL_GOOD_FACTS)
    score = compute_score(None, checks)
    assert 0 <= score["total"] <= 100
    assert score["psi_available"] is False


def test_subscores_bounded():
    checks = evaluate_checks(ALL_BAD_FACTS)
    score = compute_score(BAD_PSI, checks)
    for v in score["subscores"].values():
        assert 0 <= v <= 100
