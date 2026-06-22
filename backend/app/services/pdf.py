"""Branded PDF-Report (ReportLab) – der „Pro-Report" als Lead-Magnet.

Rein in Python erzeugt (keine System-Abhaengigkeiten -> laeuft auf Windows/Render gleich).
"""

from __future__ import annotations

import os
from io import BytesIO

from reportlab.lib import colors
from reportlab.lib.enums import TA_LEFT
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import mm
from reportlab.platypus import (
    Image,
    Paragraph,
    SimpleDocTemplate,
    Spacer,
    Table,
    TableStyle,
)

INK = colors.HexColor("#0a0e1a")
CYAN = colors.HexColor("#0e9bb8")
VIOLET = colors.HexColor("#7c4dd6")
MUTED = colors.HexColor("#64748b")
RED = colors.HexColor("#dc2626")
AMBER = colors.HexColor("#d97706")
GREEN = colors.HexColor("#16a34a")
LINE = colors.HexColor("#e2e8f0")

SEV_LABEL = {"high": "kritisch", "medium": "mittel", "low": "gering"}
SEV_COLOR = {"high": RED, "medium": AMBER, "low": colors.HexColor("#2563eb")}
CAT_LABEL = {
    "performance": "Performance",
    "mobile": "Mobil",
    "conversion": "Conversion",
    "trust": "Vertrauen",
}


def _hx(c) -> str:
    """ReportLab-Color -> '#rrggbb' fuer Inline-Markup."""
    return "#" + c.hexval()[2:]


def _eur(v: int) -> str:
    return f"{v:,}".replace(",", ".") + " €"


def _score_color(score: int):
    if score < 50:
        return RED
    if score < 70:
        return AMBER
    if score < 90:
        return colors.HexColor("#65a30d")
    return GREEN


def build_report_pdf(report: dict, screenshot_abs_path: str | None) -> bytes:
    buf = BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=A4,
        leftMargin=18 * mm,
        rightMargin=18 * mm,
        topMargin=16 * mm,
        bottomMargin=16 * mm,
        title=f"SiteScan Report – {report['domain']}",
        author="SiteScan",
    )
    ss = getSampleStyleSheet()
    h1 = ParagraphStyle("h1", parent=ss["Heading1"], fontSize=20, textColor=INK, spaceAfter=2)
    h2 = ParagraphStyle("h2", parent=ss["Heading2"], fontSize=13, textColor=INK, spaceBefore=10, spaceAfter=4)
    body = ParagraphStyle("body", parent=ss["BodyText"], fontSize=9.5, textColor=colors.HexColor("#1f2937"), leading=13)
    small = ParagraphStyle("small", parent=body, fontSize=8, textColor=MUTED)
    cell = ParagraphStyle("cell", parent=body, fontSize=8.5, leading=11)
    cell_small = ParagraphStyle("cell_small", parent=small, fontSize=7.5, leading=9.5)

    score = report["total_score"]
    loss = report["loss"]
    story: list = []

    # Header
    brand = Table(
        [[Paragraph("<b>Site<font color='#0e9bb8'>Scan</font></b>", ParagraphStyle("brand", parent=h1, fontSize=18)),
          Paragraph(f"Audit-Report<br/><font size=8 color='#64748b'>{report['domain']}</font>",
                    ParagraphStyle("r", parent=small, alignment=2))]],
        colWidths=[None, 55 * mm],
    )
    brand.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("LINEBELOW", (0, 0), (-1, -1), 1, CYAN), ("BOTTOMPADDING", (0, 0), (-1, -1), 6)]))
    story.append(brand)
    story.append(Spacer(1, 8))

    # Score + Loss hero
    sc = _score_color(score)
    score_cell = Paragraph(
        f"<font size=40 color='{_hx(sc)}'><b>{score}</b></font>"
        f"<font size=12 color='#64748b'> / 100 &nbsp; ({report['grade']})</font>",
        body,
    )
    headline = Paragraph(f"<b>{report['headline']}</b>", ParagraphStyle("hl", parent=body, fontSize=11, leading=15))
    loss_cell = Paragraph(
        f"<font size=8 color='#64748b'>Geschätzter Umsatzverlust</font><br/>"
        f"<font size=20 color='#dc2626'><b>{_eur(loss['eur_mid'])}</b></font>"
        f"<font size=9 color='#64748b'> / Monat</font><br/>"
        f"<font size=8 color='#64748b'>Spanne {_eur(loss['eur_low'])} – {_eur(loss['eur_high'])} · "
        f"≈ {_eur(loss['eur_mid'] * 12)} / Jahr</font>",
        body,
    )
    hero = Table([[score_cell, loss_cell]], colWidths=[None, 78 * mm])
    hero.setStyle(TableStyle([("VALIGN", (0, 0), (-1, -1), "MIDDLE"), ("BOX", (0, 0), (-1, -1), 0.5, LINE), ("INNERGRID", (0, 0), (-1, -1), 0.5, LINE), ("LEFTPADDING", (0, 0), (-1, -1), 10), ("RIGHTPADDING", (0, 0), (-1, -1), 10), ("TOPPADDING", (0, 0), (-1, -1), 10), ("BOTTOMPADDING", (0, 0), (-1, -1), 10)]))
    story.append(hero)
    story.append(Spacer(1, 6))
    story.append(headline)

    # Subscores
    story.append(Paragraph("Bewertung nach Bereichen", h2))
    sub = report["subscores"]
    sub_rows = [[Paragraph(f"<b>{CAT_LABEL.get(k, k)}</b>", cell), Paragraph(f"{v} / 100", cell)] for k, v in sub.items()]
    sub_tbl = Table(sub_rows, colWidths=[60 * mm, None])
    sub_tbl.setStyle(TableStyle([("LINEBELOW", (0, 0), (-1, -2), 0.4, LINE), ("TOPPADDING", (0, 0), (-1, -1), 3), ("BOTTOMPADDING", (0, 0), (-1, -1), 3)]))
    story.append(sub_tbl)
    if not report.get("psi_available", True):
        story.append(Spacer(1, 3))
        story.append(Paragraph("Hinweis: PageSpeed-Daten waren nicht verfügbar – der Score stützt sich auf die Heuristik-Checks.", small))

    # Killers
    failed = [c for c in report["checks"] if not c["passed"]]
    rank = {"high": 0, "medium": 1, "low": 2}
    failed.sort(key=lambda c: (rank.get(c["severity"], 3), -c["impact_points"]))
    story.append(Paragraph(f"Gefundene Conversion-Killer ({len(failed)})", h2))
    if failed:
        head = [Paragraph("<b>Problem</b>", cell), Paragraph("<b>Schwere</b>", cell), Paragraph("<b>Was zu tun ist</b>", cell)]
        rows = [head]
        for c in failed:
            sevc = SEV_COLOR.get(c["severity"], MUTED)
            rows.append([
                Paragraph(f"<b>{c['label_de']}</b><br/><font size=7.5 color='#64748b'>{c.get('evidence') or ''}</font>", cell_small),
                Paragraph(f"<font color='{_hx(sevc)}'><b>{SEV_LABEL.get(c['severity'], c['severity'])}</b></font>", cell_small),
                Paragraph(c.get("fix_hint") or "", cell_small),
            ])
        kt = Table(rows, colWidths=[78 * mm, 18 * mm, None])
        kt.setStyle(TableStyle([
            ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#f1f5f9")),
            ("GRID", (0, 0), (-1, -1), 0.4, LINE),
            ("VALIGN", (0, 0), (-1, -1), "TOP"),
            ("TOPPADDING", (0, 0), (-1, -1), 4),
            ("BOTTOMPADDING", (0, 0), (-1, -1), 4),
            ("LEFTPADDING", (0, 0), (-1, -1), 5),
            ("RIGHTPADDING", (0, 0), (-1, -1), 5),
        ]))
        story.append(kt)
    else:
        story.append(Paragraph("Keine kritischen Killer gefunden – stark.", body))

    # Methodology + funnel
    story.append(Paragraph("Wie der Euro-Verlust berechnet wird", h2))
    story.append(Paragraph(
        f"Modellrechnung (Benchmark {loss['benchmark_version']}), bewusst konservativ: "
        f"Besucher/Monat × rückgewinnbare Conversion × Auftragswert. Angenommen: "
        f"{loss['visitors_month']:,}".replace(",", ".") +
        f" Besucher/Monat, {_eur(loss['avg_order_value'])} Auftragswert (beide anpassbar). "
        f"Heutige Conversion ~{loss['current_cvr'] * 100:.2f}% → Median {loss['achievable_cvr'] * 100:.2f}%. "
        f"Kein garantierter Wert.", small))

    story.append(Spacer(1, 8))
    cta = Paragraph(
        "<b>Nächster Schritt:</b> Festpreis-Redesign (MeisterSeiten, 1.490–5.900 €) behebt die "
        "markierten Killer – oft amortisiert in unter einem Monat. "
        "Kontakt: putinasmaurice@gmail.com",
        ParagraphStyle("cta", parent=body, fontSize=9.5, backColor=colors.HexColor("#eef6ff"), borderColor=CYAN, borderWidth=0.5, borderPadding=8, leading=14),
    )
    story.append(cta)

    # Screenshot (optional, rechts unten als kleine Vorschau auf Seite 2 falls vorhanden)
    if screenshot_abs_path and os.path.exists(screenshot_abs_path):
        try:
            story.append(Spacer(1, 8))
            story.append(Paragraph("Mobil-Ansicht", h2))
            story.append(Image(screenshot_abs_path, width=42 * mm, height=42 * mm * (812 / 375)))
        except Exception:  # noqa: BLE001 – Screenshot ist optional
            pass

    story.append(Spacer(1, 10))
    story.append(Paragraph(
        f"Erstellt mit SiteScan · Scoring {report['scoring_version']} · "
        "Modellrechnung auf Basis offengelegter, konservativer Annahmen – kein garantierter Wert.",
        ParagraphStyle("foot", parent=small, fontSize=7, textColor=MUTED, alignment=TA_LEFT)))

    doc.build(story)
    return buf.getvalue()
