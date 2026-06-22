"""Pydantic-Schemas fuer API-Ein-/Ausgaben."""

from __future__ import annotations

from pydantic import BaseModel, EmailStr, Field, field_validator


class AuditCreate(BaseModel):
    url: str = Field(..., min_length=3, max_length=2048)

    @field_validator("url")
    @classmethod
    def strip(cls, v: str) -> str:
        return v.strip()


class AuditCreated(BaseModel):
    id: str
    slug: str
    status: str
    cached: bool = False


class AuditStatusOut(BaseModel):
    id: str
    slug: str
    status: str
    stage_message: str
    progress: int
    error: str | None = None


class CheckOut(BaseModel):
    key: str
    label_de: str
    passed: bool
    severity: str  # high | medium | low
    impact_points: int
    category: str  # performance | mobile | conversion | trust
    evidence: str | None = None
    fix_hint: str | None = None
    overlay_box: dict | None = None  # {x, y, w, h} in Screenshot-Pixeln


class LossLine(BaseModel):
    key: str
    label: str
    value: str
    source: str | None = None


class LossOut(BaseModel):
    eur_low: int
    eur_mid: int
    eur_high: int
    currency: str = "EUR"
    benchmark_version: str
    # editierbare Eingangsgroessen, damit das Frontend live nachrechnen kann
    visitors_month: int
    avg_order_value: int
    current_cvr: float
    achievable_cvr: float
    uplift_cvr: float
    band_pct: float
    breakdown: list[LossLine]
    disclaimer: str


class ReportOut(BaseModel):
    id: str
    slug: str
    input_url: str
    normalized_url: str
    domain: str
    status: str
    scoring_version: str
    created_at: str
    total_score: int
    grade: str
    subscores: dict
    checks: list[CheckOut]
    psi_available: bool
    screenshot_url: str | None
    screenshot_width: int
    screenshot_height: int
    loss: LossOut
    headline: str
    share_url: str


class LeadCreate(BaseModel):
    audit_id: str
    email: EmailStr
    company: str | None = Field(default=None, max_length=255)
    message: str | None = Field(default=None, max_length=2000)
    source: str = Field(default="report", max_length=32)
    consent: bool = False


class LeadCreated(BaseModel):
    ok: bool
    id: int


class MethodikOut(BaseModel):
    version: str
    assumptions: dict
    sources: list
