"""Versioniertes Benchmark-Profil fuer den Euro-Rechner.

Das ist die Glaubwuerdigkeits-Komponente: keine erfundene Pauschale, sondern
offengelegte, konservative Annahmen mit Quellen. Wird beim Start geseedet und
am Result per `benchmark_version` referenziert -> alte Reports bleiben reproduzierbar.

WICHTIG (laut Spec): Vor dem oeffentlichen Launch die Studienzahlen an den
Primaerquellen verifizieren und `retrieved` aktualisieren. Lieber 2.840 EUR
sauber hergeleitet als 12.000 EUR geraten.
"""

from __future__ import annotations

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from ..models import BenchmarkProfile

ACTIVE_VERSION = "2026.06"

DEFAULT_ASSUMPTIONS = {
    # Baseline-Conversion eines durchschnittlichen KMU (konservativ am unteren Rand)
    "baseline_cvr": 0.02,
    # Faktor der Ist-Conversion bei Score 0 (eine schlechte Seite konvertiert schlechter,
    # hat also mehr Aufholpotenzial). current_cvr = baseline * (min_factor + (1-min_factor)*score/100)
    "min_cvr_factor": 0.40,
    # Default-Besucher/Monat – im UI editierbar, als ANNAHME beschriftet (kein behaupteter Fakt)
    "default_visitors_month": 1000,
    # Konservativer durchschnittlicher Auftrags-/Lead-Wert (EUR), im UI editierbar
    "avg_order_value_eur": 350,
    # Verlust wird als Spanne gezeigt (+/- band_pct), Counter tickt auf die Mitte
    "band_pct": 0.25,
    # harte Deckelung des Uplifts gegen absurde Betraege
    "uplift_cap_multiple": 3.0,
}

DEFAULT_SOURCES = [
    {
        "key": "speed_conversion",
        "claim": "Schon 0,1 s schnellere Ladezeit steigert Conversions messbar; langsame Seiten verlieren Umsatz.",
        "source": "Google / Deloitte – „Milliseconds Make Millions“ (2020)",
        "url": "https://www2.deloitte.com/ie/en/pages/consulting/articles/milliseconds-make-millions.html",
        "retrieved": "2026-06-22",
    },
    {
        "key": "mobile_bounce",
        "claim": "53 % der mobilen Besuche werden abgebrochen, wenn das Laden länger als 3 s dauert.",
        "source": "Google / SOASTA Research",
        "url": "https://www.thinkwithgoogle.com/consumer-insights/consumer-trends/mobile-site-load-time-statistics/",
        "retrieved": "2026-06-22",
    },
    {
        "key": "baseline_cvr",
        "claim": "Die mediane Conversion-Rate von KMU-Websites liegt bei rund 1–3 %.",
        "source": "WordStream / Unbounce Conversion Benchmark Report",
        "url": "https://www.wordstream.com/blog/ws/2014/03/17/what-is-a-good-conversion-rate",
        "retrieved": "2026-06-22",
    },
    {
        "key": "avg_order_value",
        "claim": "Durchschnittlicher Auftrags-/Lead-Wert: konservative Annahme für KMU-Dienstleistung, im UI anpassbar.",
        "source": "Konservative Modellannahme (Nutzer überschreibbar)",
        "url": "",
        "retrieved": "2026-06-22",
    },
]


async def ensure_active_profile(session: AsyncSession) -> BenchmarkProfile:
    """Seedet das aktive Profil, falls noch nicht vorhanden."""
    existing = await session.scalar(
        select(BenchmarkProfile).where(BenchmarkProfile.version == ACTIVE_VERSION)
    )
    if existing:
        return existing

    profile = BenchmarkProfile(
        version=ACTIVE_VERSION,
        active=True,
        assumptions=DEFAULT_ASSUMPTIONS,
        sources=DEFAULT_SOURCES,
    )
    session.add(profile)
    await session.commit()
    await session.refresh(profile)
    return profile


async def get_active_profile(session: AsyncSession) -> BenchmarkProfile:
    profile = await session.scalar(
        select(BenchmarkProfile).where(BenchmarkProfile.active.is_(True))
    )
    if profile is None:
        profile = await ensure_active_profile(session)
    return profile
