"""Unit-Tests fuer PDF- und Share-Card-Generator (ohne Server)."""

from __future__ import annotations

from app.services.pdf import build_report_pdf
from app.services.sharecard import build_share_card

FAKE_REPORT = {
    "domain": "beispiel-handwerk.de",
    "total_score": 42,
    "grade": "F",
    "headline": "42/100 – kritisch. Diese Website verschenkt geschätzt ~1.400 €/Monat.",
    "scoring_version": "1.0.0",
    "psi_available": True,
    "subscores": {"performance": 40, "mobile": 55, "conversion": 30, "trust": 60},
    "checks": [
        {
            "key": "phone_cta",
            "label_de": "Klickbare Telefonnummer",
            "passed": False,
            "severity": "high",
            "impact_points": 10,
            "category": "conversion",
            "evidence": "Keine klickbare Telefonnummer gefunden.",
            "fix_hint": "tel:-Link im Header platzieren.",
            "overlay_box": None,
        },
        {
            "key": "ssl",
            "label_de": "Sichere Verbindung (SSL)",
            "passed": True,
            "severity": "high",
            "impact_points": 12,
            "category": "trust",
            "evidence": "HTTPS aktiv.",
            "fix_hint": None,
            "overlay_box": None,
        },
    ],
    "loss": {
        "eur_low": 1050,
        "eur_mid": 1400,
        "eur_high": 1750,
        "currency": "EUR",
        "benchmark_version": "2026.06",
        "visitors_month": 1000,
        "avg_order_value": 350,
        "current_cvr": 0.013,
        "achievable_cvr": 0.02,
        "uplift_cvr": 0.007,
        "band_pct": 0.25,
        "breakdown": [],
        "disclaimer": "Modellrechnung.",
    },
}


def test_pdf_is_valid_pdf():
    data = build_report_pdf(FAKE_REPORT, None)
    assert isinstance(data, bytes)
    assert data[:4] == b"%PDF"
    assert len(data) > 1500


def test_share_card_is_png():
    data = build_share_card(FAKE_REPORT)
    assert isinstance(data, bytes)
    assert data[:8] == b"\x89PNG\r\n\x1a\n"
    assert len(data) > 3000
