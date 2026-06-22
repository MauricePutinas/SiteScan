"""Crawler – holt Mobil-Screenshot, DOM-Fakten und Overlay-Regionen in EINEM Pass.

Drei Pfade, automatisch gewaehlt:
1. Playwright/Chromium (voll: echter Screenshot + Bounding-Boxen)  -> bevorzugt
2. HTTP-Fetch + BeautifulSoup (kein Screenshot/Boxen)             -> Fallback ohne Chromium
3. Mock (deterministisch, kein Netz)                              -> Demo/CI

Robustheit: harte Timeouts, neuer Context je Audit, Cleanup im finally,
http-Fallback wenn https fehlschlaegt, niemals `networkidle` (haengt an Pixeln).
"""

from __future__ import annotations

import hashlib
import re
from urllib.parse import urlparse, urlunparse

import httpx
from bs4 import BeautifulSoup

MOBILE_UA = (
    "Mozilla/5.0 (Linux; Android 12; Pixel 5) AppleWebKit/537.36 "
    "(KHTML, like Gecko) Chrome/124.0.0.0 Mobile Safari/537.36"
)
VIEWPORT = {"width": 375, "height": 812}

_BOOKING_RE = re.compile(
    r"(calendly|cal\.com|terminland|etermin|e-termin|appointlet|booking|book now|"
    r"termin\s*buchen|termin\s*vereinbaren|jetzt\s*buchen|online\s*termin)",
    re.I,
)
_IMPRESSUM_RE = re.compile(r"(impressum|datenschutz|legal\s*notice|privacy)", re.I)
_CONTACT_RE = re.compile(r"(kontakt|contact|anfrage|schreiben\s*sie)", re.I)
_SOCIAL_RE = re.compile(
    r"(facebook\.com|instagram\.com|linkedin\.com|youtube\.com|youtu\.be|tiktok\.com|xing\.com|twitter\.com|wa\.me|whatsapp)",
    re.I,
)
_MAPS_RE = re.compile(
    r"(google\.[a-z.]+/maps|maps\.google|goo\.gl/maps|maps\.app\.goo|openstreetmap)", re.I
)

# JS, das im Seitenkontext laeuft: DOM-Fakten + Overlay-Regionen (CSS-Pixel = Screenshot-Pixel bei DSF=1)
_PROBE_JS = r"""
() => {
  const clamp = (r) => {
    const x = Math.max(0, Math.round(r.left));
    const y = Math.max(0, Math.round(r.top));
    const w = Math.round(Math.min(r.width, 375 - x));
    const h = Math.round(Math.min(r.height, 812 - y));
    if (w <= 2 || h <= 2) return null;
    return { x, y, w, h };
  };
  const rectOf = (sel) => {
    const el = document.querySelector(sel);
    if (!el) return null;
    const r = el.getBoundingClientRect();
    if (r.bottom < 0 || r.top > 812) return null;
    return clamp(r);
  };
  const anchors = Array.from(document.querySelectorAll('a'));
  const text = (document.body ? document.body.innerText : '') || '';
  const linkBlob = anchors.map(a => (a.getAttribute('href')||'') + ' ' + (a.innerText||'')).join(' \n ');
  const bookingRe = /(calendly|cal\.com|terminland|etermin|appointlet|booking|book now|termin\s*buchen|termin\s*vereinbaren|jetzt\s*buchen|online\s*termin)/i;
  const impressumRe = /(impressum|datenschutz|legal notice|privacy)/i;
  const contactRe = /(kontakt|contact|anfrage)/i;
  const socialRe = /(facebook\.com|instagram\.com|linkedin\.com|youtube\.com|youtu\.be|tiktok\.com|xing\.com|twitter\.com|wa\.me|whatsapp)/i;
  const mapsRe = /(google\.[a-z.]+\/maps|maps\.google|goo\.gl\/maps|maps\.app\.goo|openstreetmap)/i;
  const imgs = Array.from(document.querySelectorAll('img'));
  const imgWithAlt = imgs.filter(i => ((i.getAttribute('alt')||'').trim().length) > 0).length;
  const iframeBlob = Array.from(document.querySelectorAll('iframe')).map(f => f.getAttribute('src')||'').join(' ');
  return {
    has_viewport_meta: !!document.querySelector('meta[name="viewport"]'),
    has_h1: !!document.querySelector('h1'),
    has_favicon: !!document.querySelector('link[rel*="icon" i]'),
    tel_links: document.querySelectorAll('a[href^="tel:"]').length,
    mailto_links: document.querySelectorAll('a[href^="mailto:"]').length,
    has_form: !!document.querySelector('form'),
    has_contact_link: contactRe.test(linkBlob),
    has_booking: bookingRe.test(linkBlob),
    has_impressum: impressumRe.test(linkBlob),
    has_social: socialRe.test(linkBlob),
    has_maps: mapsRe.test(linkBlob) || mapsRe.test(iframeBlob),
    img_count: imgs.length,
    img_with_alt: imgWithAlt,
    title: document.title || '',
    regions: {
      header: rectOf('header, [role="banner"], nav') || { x: 0, y: 0, w: 375, h: 88 },
      hero: rectOf('h1') || { x: 0, y: 96, w: 375, h: 220 },
      footer: rectOf('footer') || { x: 0, y: 712, w: 375, h: 100 },
      full: { x: 0, y: 0, w: 375, h: 812 },
    },
  };
}
"""

# Welche Killer-Markierung welche Region bekommt
_CHECK_REGION = {
    "ssl": "header",
    "viewport_meta": "full",
    "phone_cta": "header",
    "contact": "header",
    "booking": "hero",
    "impressum": "footer",
    "h1": "hero",
    "favicon": "header",
    "social": "footer",
    "maps": "hero",
}


def _boxes_from_regions(regions: dict) -> dict:
    return {key: regions.get(region) for key, region in _CHECK_REGION.items()}


def _http_to_https_variants(url: str) -> list[str]:
    p = urlparse(url)
    variants = [url]
    if p.scheme == "https":
        variants.append(urlunparse(("http", p.netloc, p.path, "", p.query, "")))
    return variants


# --------------------------------------------------------------------------- #
# Playwright-Manager (langlebiger Browser-Singleton)
# --------------------------------------------------------------------------- #
class BrowserManager:
    def __init__(self) -> None:
        self._pw = None
        self._browser = None
        self.available = False

    async def start(self) -> None:
        try:
            from playwright.async_api import async_playwright

            self._pw = await async_playwright().start()
            self._browser = await self._pw.chromium.launch(
                headless=True,
                args=["--no-sandbox", "--disable-dev-shm-usage", "--disable-gpu"],
            )
            self.available = True
        except Exception:  # noqa: BLE001 – ohne Chromium laeuft der Fallback
            self.available = False
            self._browser = None
            self._pw = None

    async def stop(self) -> None:
        try:
            if self._browser:
                await self._browser.close()
            if self._pw:
                await self._pw.stop()
        except Exception:  # noqa: BLE001
            pass

    async def probe(self, url: str, *, screenshot_path: str, nav_timeout_ms: int) -> dict:
        if not self.available or not self._browser:
            raise RuntimeError("Browser nicht verfuegbar")

        context = await self._browser.new_context(
            viewport=VIEWPORT,
            device_scale_factor=1,
            is_mobile=True,
            user_agent=MOBILE_UA,
            locale="de-DE",
        )
        try:
            page = await context.new_page()
            page.set_default_timeout(nav_timeout_ms)
            last_err: Exception | None = None
            scheme_https = False
            for candidate in _http_to_https_variants(url):
                try:
                    await page.goto(candidate, wait_until="domcontentloaded", timeout=nav_timeout_ms)
                    scheme_https = candidate.startswith("https")
                    last_err = None
                    break
                except Exception as exc:  # noqa: BLE001
                    last_err = exc
                    continue
            if last_err is not None:
                raise last_err

            await page.wait_for_timeout(900)
            facts: dict = await page.evaluate(_PROBE_JS)
            await page.screenshot(path=screenshot_path, full_page=False)

            facts["scheme_https"] = scheme_https
            facts["ssl_valid"] = scheme_https  # Playwright bricht bei Cert-Fehler ab -> ok=valide
            facts["boxes"] = _boxes_from_regions(facts.pop("regions", {}))
            facts["screenshot"] = True
            facts["source"] = "playwright"
            return facts
        finally:
            await context.close()


# --------------------------------------------------------------------------- #
# HTTP-Fallback (kein Chromium)
# --------------------------------------------------------------------------- #
async def probe_via_http(url: str, *, timeout: float = 15.0) -> dict:
    last_err: Exception | None = None
    for candidate in _http_to_https_variants(url):
        try:
            async with httpx.AsyncClient(
                timeout=timeout, follow_redirects=True, headers={"User-Agent": MOBILE_UA}
            ) as client:
                resp = await client.get(candidate)
                resp.raise_for_status()
                html = resp.text
                scheme_https = str(resp.url).startswith("https")
                return _facts_from_html(html, scheme_https=scheme_https)
        except Exception as exc:  # noqa: BLE001
            last_err = exc
            continue
    raise last_err if last_err else RuntimeError("nicht erreichbar")


def _facts_from_html(html: str, *, scheme_https: bool) -> dict:
    soup = BeautifulSoup(html, "html.parser")
    anchors = soup.find_all("a")
    blob = " ".join(
        f"{a.get('href', '')} {a.get_text(' ', strip=True)}" for a in anchors
    )
    iframe_blob = " ".join(f.get("src", "") or "" for f in soup.find_all("iframe"))
    imgs = soup.find_all("img")
    img_with_alt = len([i for i in imgs if (i.get("alt") or "").strip()])
    return {
        "has_viewport_meta": soup.find("meta", attrs={"name": "viewport"}) is not None,
        "has_h1": soup.find("h1") is not None,
        "has_favicon": soup.find("link", rel=lambda v: v and "icon" in v.lower()) is not None,
        "tel_links": len([a for a in anchors if (a.get("href") or "").startswith("tel:")]),
        "mailto_links": len([a for a in anchors if (a.get("href") or "").startswith("mailto:")]),
        "has_form": soup.find("form") is not None,
        "has_contact_link": bool(_CONTACT_RE.search(blob)),
        "has_booking": bool(_BOOKING_RE.search(blob)),
        "has_impressum": bool(_IMPRESSUM_RE.search(blob)),
        "has_social": bool(_SOCIAL_RE.search(blob)),
        "has_maps": bool(_MAPS_RE.search(blob) or _MAPS_RE.search(iframe_blob)),
        "img_count": len(imgs),
        "img_with_alt": img_with_alt,
        "title": (soup.title.string or "").strip() if soup.title else "",
        "scheme_https": scheme_https,
        "ssl_valid": scheme_https,
        "boxes": {},
        "screenshot": False,
        "source": "http",
    }


# --------------------------------------------------------------------------- #
# Mock (deterministisch je Domain – Demo/CI ohne Netz)
# --------------------------------------------------------------------------- #
def mock_facts(domain: str) -> dict:
    h = int(hashlib.sha256(domain.encode()).hexdigest(), 16)

    def bit(n: int) -> bool:
        return bool((h >> n) & 1)

    return {
        "has_viewport_meta": bit(1),
        "has_h1": bit(2) or bit(7),
        "has_favicon": bit(3),
        "tel_links": 1 if bit(4) else 0,
        "mailto_links": 1 if bit(5) else 0,
        "has_form": bit(6),
        "has_contact_link": bit(8),
        "has_booking": bit(9) and bit(2),
        "has_impressum": bit(10),
        "has_social": bit(11),
        "has_maps": bit(12),
        "img_count": 8,
        "img_with_alt": 6 if bit(13) else 1,
        "title": f"{domain} – Startseite",
        "scheme_https": bit(0),
        "ssl_valid": bit(0),
        "boxes": _boxes_from_regions(
            {
                "header": {"x": 0, "y": 0, "w": 375, "h": 88},
                "hero": {"x": 0, "y": 96, "w": 375, "h": 220},
                "footer": {"x": 0, "y": 712, "w": 375, "h": 100},
                "full": {"x": 0, "y": 0, "w": 375, "h": 812},
            }
        ),
        "screenshot": False,
        "source": "mock",
        # Pseudo-PSI fuer den Mock, damit der Score realistisch streut
        "_mock_psi": {
            "performance": round(0.25 + ((h >> 11) % 70) / 100, 2),
            "seo": round(0.55 + ((h >> 17) % 45) / 100, 2),
            "best_practices": round(0.5 + ((h >> 23) % 50) / 100, 2),
            "accessibility": round(0.5 + ((h >> 29) % 50) / 100, 2),
            "lcp_ms": 1800 + (h % 4000),
            "cls": round((h % 30) / 100, 2),
            "tbt_ms": 100 + (h % 600),
            "fcp_ms": 1200 + (h % 2500),
        },
    }


browser_manager = BrowserManager()
