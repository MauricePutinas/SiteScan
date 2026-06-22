"""Zentrale Konfiguration. Liest aus Umgebung / .env, mit sicheren Defaults.

Designprinzip: SiteScan muss OHNE jede Konfiguration starten und laufen
(Mock-/Degradation-Pfade greifen automatisch). Keys verbessern nur die Tiefe.
"""

from __future__ import annotations

from functools import lru_cache

from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
        case_sensitive=False,
    )

    # Externe Dienste
    pagespeed_api_key: str = ""

    # Betriebsmodi
    mock_mode: bool = False
    disable_browser: bool = False

    # Caching & Missbrauchsschutz
    cache_ttl_hours: int = 24
    rate_limit_per_hour: int = 5
    global_daily_cap: int = 2000
    max_concurrency: int = 3

    # Timeouts
    audit_timeout_seconds: int = 60
    psi_timeout_seconds: int = 20
    nav_timeout_ms: int = 25_000

    # Persistenz & Pfade
    database_url: str = "sqlite+aiosqlite:///./data/sitescan.db"
    screenshot_dir: str = "./data/screenshots"

    # URLs
    base_url: str = "http://localhost:8000"
    # Optionaler absoluter Basis-URL fuer Screenshot-Assets (Prod/CDN). Leer = relativ (Dev-Proxy).
    asset_base_url: str = ""
    # Oeffentliche Basis-URL der Seite (fuer OG-Tags / Share-Redirect). Leer = relativ.
    public_base_url: str = ""
    cors_origins: str = (
        "http://localhost:5173,http://127.0.0.1:5173,"
        "http://localhost:5247,http://127.0.0.1:5247"
    )

    @field_validator("mock_mode", "disable_browser", mode="before")
    @classmethod
    def _coerce_bool(cls, v: object) -> bool:
        """Leere ENV-Strings (z. B. MOCK_MODE=) sicher als False interpretieren."""
        if isinstance(v, str):
            return v.strip().lower() in ("1", "true", "yes", "on")
        return bool(v)

    @property
    def cors_origin_list(self) -> list[str]:
        return [o.strip() for o in self.cors_origins.split(",") if o.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
