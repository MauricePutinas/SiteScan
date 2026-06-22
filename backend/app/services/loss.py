"""Euro-Verlust-Rechner.

Formel (offengelegt, konservativ):
    Verlust/Monat = Besucher/Monat x rueckgewinnbare Conversion x Auftragswert

- Besucher: Annahme (default aus Profil), im UI editierbar -> kein behaupteter Fakt.
- Ist-Conversion: aus Score abgeleitet (schlechte Seite konvertiert schlechter).
- Erreichbare Conversion: Branchen-Median (baseline) -> Fix bringt auf Median, nicht darueber.
- Uplift hart gedeckelt -> keine absurden Betraege.
- Ergebnis als SPANNE; der Counter tickt auf die Mitte.

Deterministisch & reproduzierbar via benchmark_version.
"""

from __future__ import annotations


def _fmt_eur(v: float) -> str:
    return f"{round(v):,}".replace(",", ".") + " €"


def _fmt_pct(v: float) -> str:
    return f"{v * 100:.2f} %".replace(".", ",")


def compute_loss(
    *,
    score: int,
    assumptions: dict,
    version: str,
    visitors_month: int | None = None,
    avg_order_value: int | None = None,
) -> dict:
    baseline = float(assumptions["baseline_cvr"])
    min_factor = float(assumptions["min_cvr_factor"])
    band = float(assumptions["band_pct"])
    cap = float(assumptions["uplift_cap_multiple"])

    visitors = int(visitors_month or assumptions["default_visitors_month"])
    aov = int(avg_order_value or assumptions["avg_order_value_eur"])
    visitors = max(0, visitors)
    aov = max(0, aov)

    quality = max(0, min(100, score)) / 100.0
    current_cvr = baseline * (min_factor + (1.0 - min_factor) * quality)
    achievable_cvr = baseline
    uplift_cvr = max(0.0, achievable_cvr - current_cvr)
    uplift_cvr = min(uplift_cvr, current_cvr * cap)

    recovered_orders = visitors * uplift_cvr
    mid = recovered_orders * aov
    low = mid * (1.0 - band)
    high = mid * (1.0 + band)

    breakdown = [
        {
            "key": "visitors",
            "label": "Besucher / Monat",
            "value": f"{visitors:,}".replace(",", "."),
            "source": "Annahme – an Ihre echte Zahl anpassbar",
        },
        {
            "key": "current_cvr",
            "label": "Heutige Conversion (geschätzt)",
            "value": _fmt_pct(current_cvr),
            "source": "Aus Score abgeleitet · Baseline: WordStream/Unbounce (1–3 %)",
        },
        {
            "key": "achievable_cvr",
            "label": "Erreichbare Conversion (Branchen-Median)",
            "value": _fmt_pct(achievable_cvr),
            "source": "WordStream/Unbounce Conversion Benchmark",
        },
        {
            "key": "uplift_cvr",
            "label": "Rückgewinnbare Conversion",
            "value": "+" + _fmt_pct(uplift_cvr),
            "source": "Differenz, gedeckelt auf das " + f"{cap:g}".replace(".", ",") + "-fache",
        },
        {
            "key": "recovered_orders",
            "label": "Zusätzliche Anfragen / Monat",
            "value": f"{recovered_orders:.1f}".replace(".", ","),
            "source": "Besucher × rückgewinnbare Conversion",
        },
        {
            "key": "avg_order_value",
            "label": "Ø Auftrags-/Lead-Wert",
            "value": _fmt_eur(aov),
            "source": "Konservative Annahme – anpassbar",
        },
    ]

    return {
        "eur_low": round(low),
        "eur_mid": round(mid),
        "eur_high": round(high),
        "currency": "EUR",
        "benchmark_version": version,
        "visitors_month": visitors,
        "avg_order_value": aov,
        "current_cvr": round(current_cvr, 5),
        "achievable_cvr": round(achievable_cvr, 5),
        "uplift_cvr": round(uplift_cvr, 5),
        "band_pct": band,
        "breakdown": breakdown,
        "disclaimer": (
            f"Modellrechnung auf Basis offengelegter, konservativer Annahmen "
            f"(Benchmark {version}) – kein garantierter Wert. Besucherzahl und "
            f"Auftragswert sind anpassbar; der Betrag rechnet live nach."
        ),
    }
