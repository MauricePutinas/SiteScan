"""Euro-Verlust-Rechner – Konsistenz, Spanne, Monotonie, Skalierung."""

from __future__ import annotations

from app.services.benchmark import DEFAULT_ASSUMPTIONS

from app.services.loss import compute_loss

A = DEFAULT_ASSUMPTIONS
V = "2026.06"


def test_band_ordering():
    r = compute_loss(score=45, assumptions=A, version=V)
    assert r["eur_low"] <= r["eur_mid"] <= r["eur_high"]


def test_worse_score_means_more_recoverable_loss():
    bad = compute_loss(score=25, assumptions=A, version=V)
    good = compute_loss(score=85, assumptions=A, version=V)
    assert bad["eur_mid"] >= good["eur_mid"]


def test_scales_linearly_with_visitors():
    one = compute_loss(score=40, assumptions=A, version=V, visitors_month=1000)
    two = compute_loss(score=40, assumptions=A, version=V, visitors_month=2000)
    assert two["eur_mid"] == 2 * one["eur_mid"]


def test_overrides_are_reflected():
    r = compute_loss(score=40, assumptions=A, version=V, visitors_month=500, avg_order_value=900)
    assert r["visitors_month"] == 500
    assert r["avg_order_value"] == 900


def test_uplift_capped():
    r = compute_loss(score=0, assumptions=A, version=V)
    assert r["uplift_cvr"] <= r["current_cvr"] * A["uplift_cap_multiple"] + 1e-9


def test_breakdown_present():
    r = compute_loss(score=50, assumptions=A, version=V)
    keys = {line["key"] for line in r["breakdown"]}
    assert {"visitors", "current_cvr", "uplift_cvr", "avg_order_value"} <= keys
    assert r["disclaimer"]
