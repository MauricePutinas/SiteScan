"""URL-Normalisierung + SSRF-Schutz.

Ein oeffentliches Tool laedt beliebige URLs -> ohne Schutz ein offenes Tor zu
internen Diensten / Cloud-Metadaten. Regeln:
- nur http/https
- DNS aufloesen, ALLE aufgeloesten IPs gegen Blocklist (privat/loopback/link-local/metadata)
- Re-Check nach jedem Redirect-Hop (DNS-Rebinding-Schutz) erledigt der Crawler
"""

from __future__ import annotations

import ipaddress
import socket
from dataclasses import dataclass
from urllib.parse import urlparse, urlunparse


class InvalidURLError(ValueError):
    pass


class SSRFError(ValueError):
    pass


# zusaetzliche, explizit gesperrte Bereiche (Cloud-Metadaten etc.)
_BLOCKED_NETS = [
    ipaddress.ip_network("169.254.0.0/16"),   # link-local / AWS-Metadata 169.254.169.254
    ipaddress.ip_network("fe80::/10"),         # IPv6 link-local
    ipaddress.ip_network("::1/128"),           # IPv6 loopback
    ipaddress.ip_network("fc00::/7"),          # IPv6 unique local
]


@dataclass
class NormalizedTarget:
    input_url: str
    normalized_url: str
    domain: str
    resolved_ips: list[str]


def _ip_is_blocked(ip_str: str) -> bool:
    try:
        ip = ipaddress.ip_address(ip_str)
    except ValueError:
        return True
    if (
        ip.is_private
        or ip.is_loopback
        or ip.is_link_local
        or ip.is_multicast
        or ip.is_reserved
        or ip.is_unspecified
    ):
        return True
    return any(ip in net for net in _BLOCKED_NETS)


def resolve_host(host: str) -> list[str]:
    """Loest einen Hostnamen zu allen IPs auf (IPv4 + IPv6)."""
    try:
        infos = socket.getaddrinfo(host, None, proto=socket.IPPROTO_TCP)
    except socket.gaierror as exc:
        raise InvalidURLError(f"Domain nicht auffindbar: {host}") from exc
    ips = sorted({info[4][0] for info in infos})
    if not ips:
        raise InvalidURLError(f"Keine IP fuer {host}")
    return ips


def assert_public_ips(ips: list[str]) -> None:
    for ip in ips:
        if _ip_is_blocked(ip):
            raise SSRFError("Ziel-Adresse ist nicht oeffentlich erreichbar (blockiert).")


def normalize_and_validate(raw: str) -> NormalizedTarget:
    """Normalisiert eine Nutzereingabe und stellt sicher, dass das Ziel oeffentlich ist."""
    raw = (raw or "").strip()
    if not raw:
        raise InvalidURLError("Bitte eine Domain eingeben.")

    # Schema ergaenzen, falls der Nutzer nur "firma.de" eingibt
    if "://" not in raw:
        raw = "https://" + raw

    parsed = urlparse(raw)
    if parsed.scheme not in ("http", "https"):
        raise InvalidURLError("Nur http/https werden unterstuetzt.")

    host = (parsed.hostname or "").lower().strip(".")
    if not host:
        raise InvalidURLError("Ungueltige Domain.")

    # offensichtliche lokale Namen sofort sperren (vor der Punkt-Pruefung)
    if host in {"localhost"} or host.endswith(".localhost") or host.endswith(".local"):
        raise SSRFError("Lokale Hosts sind nicht erlaubt.")

    if "." not in host:
        raise InvalidURLError("Ungueltige Domain.")

    ips = resolve_host(host)
    assert_public_ips(ips)

    # kanonische, gecachte Form: https, Host kleingeschrieben, kein Fragment, Pfad / falls leer
    netloc = host
    if parsed.port and parsed.port not in (80, 443):
        netloc = f"{host}:{parsed.port}"
    path = parsed.path or "/"
    normalized = urlunparse((parsed.scheme, netloc, path, "", parsed.query, ""))

    return NormalizedTarget(
        input_url=raw,
        normalized_url=normalized,
        domain=host,
        resolved_ips=ips,
    )
