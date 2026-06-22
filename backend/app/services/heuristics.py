"""Heuristik-Checks auf der Startseite – die fuer GFs verstaendlichen Conversion-Killer.

Jeder Check liefert: passed, severity, impact_points (Score-Abzug bei Fehlen),
category, Klartext-Evidence + Fix-Hinweis und optional eine overlay_box fuer die
rote Markierung im Screenshot.
"""

from __future__ import annotations

from collections.abc import Callable
from dataclasses import dataclass


@dataclass(frozen=True)
class CheckDef:
    key: str
    label_de: str
    category: str  # performance | mobile | conversion | trust
    severity: str  # high | medium | low
    impact_points: int
    predicate: Callable[[dict], bool]
    evidence_ok: str
    evidence_fail: str
    fix_hint: str


CHECK_DEFS: list[CheckDef] = [
    CheckDef(
        key="ssl",
        label_de="Sichere Verbindung (SSL)",
        category="trust",
        severity="high",
        impact_points=12,
        predicate=lambda f: bool(f.get("scheme_https") and f.get("ssl_valid", True)),
        evidence_ok="Die Seite ist per HTTPS verschlüsselt.",
        evidence_fail="Keine gültige HTTPS-Verschlüsselung – Browser warnen Besucher mit „Nicht sicher“.",
        fix_hint="Gültiges SSL-Zertifikat einrichten und alles auf https umleiten.",
    ),
    CheckDef(
        key="viewport_meta",
        label_de="Mobil-optimiert (Viewport)",
        category="mobile",
        severity="high",
        impact_points=12,
        predicate=lambda f: bool(f.get("has_viewport_meta")),
        evidence_ok="Ein Viewport-Tag ist gesetzt – die Seite skaliert auf dem Handy.",
        evidence_fail="Kein Mobile-Viewport – die Seite wirkt auf dem Handy winzig/zerschossen, obwohl >60 % der Besucher mobil kommen.",
        fix_hint="Responsives Layout + <meta name=viewport> mit Mobile-First-Design.",
    ),
    CheckDef(
        key="phone_cta",
        label_de="Klickbare Telefonnummer",
        category="conversion",
        severity="high",
        impact_points=10,
        predicate=lambda f: int(f.get("tel_links", 0)) > 0,
        evidence_ok="Es gibt eine klickbare Telefonnummer (tel:).",
        evidence_fail="Keine klickbare Telefonnummer – mobile Interessenten können nicht mit einem Tipp anrufen.",
        fix_hint="Telefonnummer als tel:-Link sichtbar im Header und am Seitenende platzieren.",
    ),
    CheckDef(
        key="contact",
        label_de="Kontaktweg sichtbar",
        category="conversion",
        severity="medium",
        impact_points=8,
        predicate=lambda f: bool(
            int(f.get("mailto_links", 0)) > 0 or f.get("has_contact_link") or f.get("has_form")
        ),
        evidence_ok="Ein klarer Kontaktweg (E-Mail/Formular/Kontaktseite) ist vorhanden.",
        evidence_fail="Kein klar erkennbarer Kontaktweg – Anfragen versanden, bevor sie entstehen.",
        fix_hint="Sichtbares Kontaktformular oder mailto-Link „über der Falz“ einbauen.",
    ),
    CheckDef(
        key="booking",
        label_de="Online-Terminbuchung",
        category="conversion",
        severity="medium",
        impact_points=8,
        predicate=lambda f: bool(f.get("has_booking")),
        evidence_ok="Eine Online-Terminbuchung ist verlinkt.",
        evidence_fail="Keine Online-Terminbuchung – jeder Termin kostet ein Telefonat zur Geschäftszeit.",
        fix_hint="Termin-Tool (z. B. Calendly/Cal.com) prominent als „Termin buchen“ einbinden.",
    ),
    CheckDef(
        key="impressum",
        label_de="Impressum / Datenschutz",
        category="trust",
        severity="high",
        impact_points=8,
        predicate=lambda f: bool(f.get("has_impressum")),
        evidence_ok="Impressum/Datenschutz ist verlinkt.",
        evidence_fail="Kein verlinktes Impressum/Datenschutz gefunden – in Deutschland abmahnfähig und ein Vertrauens-Killer.",
        fix_hint="Impressum und Datenschutzerklärung im Footer verlinken (Pflicht nach DDG/DSGVO).",
    ),
    CheckDef(
        key="h1",
        label_de="Klare Hauptüberschrift (H1)",
        category="trust",
        severity="low",
        impact_points=4,
        predicate=lambda f: bool(f.get("has_h1")),
        evidence_ok="Eine H1-Hauptüberschrift ist vorhanden.",
        evidence_fail="Keine H1-Hauptüberschrift – Google und Besucher erkennen das Hauptthema nicht sofort.",
        fix_hint="Eine prägnante H1 mit dem Kernnutzen ganz oben setzen.",
    ),
    CheckDef(
        key="favicon",
        label_de="Favicon",
        category="trust",
        severity="low",
        impact_points=2,
        predicate=lambda f: bool(f.get("has_favicon")),
        evidence_ok="Ein Favicon ist gesetzt.",
        evidence_fail="Kein Favicon – wirkt im Browser-Tab unprofessionell/unfertig.",
        fix_hint="Ein Favicon im Marken-Look hinterlegen.",
    ),
    CheckDef(
        key="title",
        label_de="Aussagekräftiger Seitentitel",
        category="trust",
        severity="low",
        impact_points=4,
        predicate=lambda f: len((f.get("title") or "").strip()) >= 5,
        evidence_ok="Die Seite hat einen aussagekräftigen Titel.",
        evidence_fail="Kein aussagekräftiger Seitentitel – schwächt Google-Treffer und das Browser-Tab.",
        fix_hint="Einen prägnanten <title> mit Firma + Leistung + Ort setzen.",
    ),
    CheckDef(
        key="image_alt",
        label_de="Bilder mit Alt-Text",
        category="trust",
        severity="low",
        impact_points=3,
        predicate=lambda f: int(f.get("img_count", 0)) == 0
        or int(f.get("img_with_alt", 0)) / max(1, int(f.get("img_count", 0))) >= 0.6,
        evidence_ok="Die meisten Bilder haben Alt-Texte.",
        evidence_fail="Viele Bilder ohne Alt-Text – schlecht für Barrierefreiheit und Google-Bildersuche.",
        fix_hint="Allen inhaltsrelevanten Bildern beschreibende Alt-Texte geben.",
    ),
    CheckDef(
        key="social",
        label_de="Social-Media-Präsenz verlinkt",
        category="trust",
        severity="low",
        impact_points=3,
        predicate=lambda f: bool(f.get("has_social")),
        evidence_ok="Social-Media-Profile sind verlinkt.",
        evidence_fail="Keine Social-Media-Verlinkung – ein erwartetes Trust-Signal fehlt.",
        fix_hint="Profile (Instagram/Facebook/LinkedIn) im Footer verlinken.",
    ),
    CheckDef(
        key="maps",
        label_de="Standort / Karte sichtbar",
        category="conversion",
        severity="low",
        impact_points=4,
        predicate=lambda f: bool(f.get("has_maps")),
        evidence_ok="Standort/Karte ist eingebunden.",
        evidence_fail="Kein Standort/keine Karte gefunden – lokale Kunden finden den Weg zu Ihnen schlechter.",
        fix_hint="Google-Maps-Einbettung oder Adress-Link mit Karte auf der Startseite ergänzen.",
    ),
]


def evaluate_checks(facts: dict) -> list[dict]:
    boxes: dict = facts.get("boxes") or {}
    results: list[dict] = []
    for cd in CHECK_DEFS:
        passed = bool(cd.predicate(facts))
        results.append(
            {
                "key": cd.key,
                "label_de": cd.label_de,
                "category": cd.category,
                "severity": cd.severity,
                "impact_points": cd.impact_points,
                "passed": passed,
                "evidence": cd.evidence_ok if passed else cd.evidence_fail,
                "fix_hint": None if passed else cd.fix_hint,
                "overlay_box": None if passed else boxes.get(cd.key),
            }
        )
    return results
