"""Teilbare Dark-Glow Share-Karte (1200x630, OG-Format) via Pillow.

Wird als og:image fuer Link-Previews UND als Download-Asset genutzt – der „Share-Loop".
"""

from __future__ import annotations

from io import BytesIO

from PIL import Image, ImageDraw, ImageFont

W, H = 1200, 630

_FONT_CANDIDATES_BOLD = [
    "C:/Windows/Fonts/arialbd.ttf",
    "C:/Windows/Fonts/segoeuib.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/Library/Fonts/Arial Bold.ttf",
]
_FONT_CANDIDATES = [
    "C:/Windows/Fonts/arial.ttf",
    "C:/Windows/Fonts/segoeui.ttf",
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/Library/Fonts/Arial.ttf",
]


def _font(size: int, bold: bool = False) -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for path in _FONT_CANDIDATES_BOLD if bold else _FONT_CANDIDATES:
        try:
            return ImageFont.truetype(path, size)
        except Exception:  # noqa: BLE001
            continue
    return ImageFont.load_default()


def _eur(v: int) -> str:
    return f"{v:,}".replace(",", ".") + " €"


def _score_color(score: int) -> tuple[int, int, int]:
    if score < 50:
        return (239, 68, 68)
    if score < 70:
        return (245, 158, 11)
    if score < 90:
        return (163, 230, 53)
    return (34, 197, 94)


def _glow(draw: ImageDraw.ImageDraw, cx: int, cy: int, r: int, color: tuple[int, int, int], alpha: int) -> None:
    for i in range(6, 0, -1):
        a = int(alpha * i / 6 / 6)
        rr = int(r * i / 6)
        draw.ellipse([cx - rr, cy - rr, cx + rr, cy + rr], fill=color + (a,))


def build_share_card(report: dict) -> bytes:
    score = int(report["total_score"])
    loss_mid = int(report["loss"]["eur_mid"])
    domain = str(report["domain"])[:42]
    sc = _score_color(score)

    base = Image.new("RGB", (W, H), (6, 8, 15))
    glow = Image.new("RGBA", (W, H), (0, 0, 0, 0))
    gdraw = ImageDraw.Draw(glow)
    _glow(gdraw, 180, 90, 520, (34, 211, 238), 90)
    _glow(gdraw, 1080, 40, 520, (168, 85, 247), 80)
    _glow(gdraw, 320, 560, 460, (236, 72, 153), 60)
    base = Image.alpha_composite(base.convert("RGBA"), glow).convert("RGB")
    d = ImageDraw.Draw(base)

    # subtle grid
    for x in range(0, W, 48):
        d.line([(x, 0), (x, H)], fill=(16, 22, 38))
    for y in range(0, H, 48):
        d.line([(0, y), (W, y)], fill=(14, 20, 34))

    # Score ring (left)
    cx, cy, R, width = 250, 315, 150, 26
    d.ellipse([cx - R, cy - R, cx + R, cy + R], outline=(40, 48, 70), width=width)
    extent = 360 * max(0, min(100, score)) / 100
    d.arc([cx - R, cy - R, cx + R, cy + R], start=-90, end=-90 + extent, fill=sc, width=width)
    f_score = _font(96, bold=True)
    txt = str(score)
    tb = d.textbbox((0, 0), txt, font=f_score)
    d.text((cx - (tb[2] - tb[0]) / 2, cy - (tb[3] - tb[1]) / 2 - tb[1] - 18), txt, font=f_score, fill=sc)
    f_of = _font(26)
    d.text((cx - 38, cy + 42), "von 100", font=f_of, fill=(148, 163, 184))

    # Right column
    rx = 470
    f_brand = _font(34, bold=True)
    d.text((rx, 110), "SiteScan", font=f_brand, fill=(231, 236, 245))
    d.text((rx + 178, 118), "Website-Audit", font=_font(22), fill=(148, 163, 184))

    f_domain = _font(40, bold=True)
    d.text((rx, 175), domain, font=f_domain, fill=(231, 236, 245))

    d.text((rx, 270), "Geschätzter Umsatzverlust", font=_font(26), fill=(148, 163, 184))
    f_loss = _font(82, bold=True)
    d.text((rx, 305), _eur(loss_mid), font=f_loss, fill=(251, 113, 133))
    d.text((rx, 405), "pro Monat verschenkt", font=_font(30), fill=(203, 213, 225))

    d.text((rx, 488), f"≈ {_eur(loss_mid * 12)} pro Jahr", font=_font(26), fill=(148, 163, 184))

    # footer line
    d.line([(60, 560), (W - 60, 560)], fill=(40, 48, 70), width=2)
    d.text((60, 578), "Teste deine Website in 60 Sekunden – kostenlos", font=_font(24), fill=(148, 163, 184))

    out = BytesIO()
    base.save(out, format="PNG")
    return out.getvalue()
