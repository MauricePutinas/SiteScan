"""Datenmodell.

Audit (1) --- (1) AuditResult
Audit (1) --- (n) Lead
BenchmarkProfile: versionierte Annahmen fuer den Euro-Rechner (Glaubwuerdigkeit).
"""

from __future__ import annotations

import enum
from datetime import datetime, timezone

from sqlalchemy import JSON, DateTime, Enum, Float, ForeignKey, Integer, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from .database import Base


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class AuditStatus(str, enum.Enum):
    queued = "queued"
    crawling = "crawling"
    measuring = "measuring"
    scoring = "scoring"
    done = "done"
    failed = "failed"


class Audit(Base):
    __tablename__ = "audits"

    id: Mapped[str] = mapped_column(String(36), primary_key=True)
    slug: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    input_url: Mapped[str] = mapped_column(String(2048))
    normalized_url: Mapped[str] = mapped_column(String(2048))
    domain: Mapped[str] = mapped_column(String(255), index=True)
    status: Mapped[AuditStatus] = mapped_column(
        Enum(AuditStatus), default=AuditStatus.queued, index=True
    )
    stage_message: Mapped[str] = mapped_column(String(255), default="In Warteschlange…")
    progress: Mapped[int] = mapped_column(Integer, default=0)
    error: Mapped[str | None] = mapped_column(Text, nullable=True)
    scoring_version: Mapped[str] = mapped_column(String(16), default="1.0.0")
    client_ip: Mapped[str | None] = mapped_column(String(64), nullable=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    completed_at: Mapped[datetime | None] = mapped_column(DateTime(timezone=True), nullable=True)

    result: Mapped["AuditResult | None"] = relationship(
        back_populates="audit", uselist=False, cascade="all, delete-orphan"
    )
    leads: Mapped[list["Lead"]] = relationship(back_populates="audit", cascade="all, delete-orphan")


class AuditResult(Base):
    __tablename__ = "audit_results"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[str] = mapped_column(ForeignKey("audits.id"), unique=True, index=True)

    total_score: Mapped[int] = mapped_column(Integer)
    subscores: Mapped[dict] = mapped_column(JSON, default=dict)  # {performance, mobile, conversion, trust}
    grade: Mapped[str] = mapped_column(String(2), default="F")

    checks: Mapped[list] = mapped_column(JSON, default=list)  # Liste von Check-Dicts
    psi_raw: Mapped[dict | None] = mapped_column(JSON, nullable=True)
    psi_available: Mapped[bool] = mapped_column(default=True)

    screenshot_path: Mapped[str | None] = mapped_column(String(512), nullable=True)
    screenshot_width: Mapped[int] = mapped_column(Integer, default=375)
    screenshot_height: Mapped[int] = mapped_column(Integer, default=812)

    # Euro-Rechner
    loss_eur_low: Mapped[int] = mapped_column(Integer, default=0)
    loss_eur_mid: Mapped[int] = mapped_column(Integer, default=0)
    loss_eur_high: Mapped[int] = mapped_column(Integer, default=0)
    loss_breakdown: Mapped[dict] = mapped_column(JSON, default=dict)
    benchmark_version: Mapped[str] = mapped_column(String(24), default="")

    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    audit: Mapped["Audit"] = relationship(back_populates="result")


class Lead(Base):
    __tablename__ = "leads"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    audit_id: Mapped[str] = mapped_column(ForeignKey("audits.id"), index=True)
    email: Mapped[str] = mapped_column(String(320))
    company: Mapped[str | None] = mapped_column(String(255), nullable=True)
    message: Mapped[str | None] = mapped_column(Text, nullable=True)
    source: Mapped[str] = mapped_column(String(32), default="report")  # report | cta | pdf_gate
    consent: Mapped[bool] = mapped_column(default=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)

    audit: Mapped["Audit"] = relationship(back_populates="leads")


class BenchmarkProfile(Base):
    """Versionierte Annahmen des Euro-Rechners. Alte Reports bleiben reproduzierbar."""

    __tablename__ = "benchmark_profiles"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    version: Mapped[str] = mapped_column(String(24), unique=True, index=True)
    active: Mapped[bool] = mapped_column(default=False, index=True)
    assumptions: Mapped[dict] = mapped_column(JSON, default=dict)
    sources: Mapped[list] = mapped_column(JSON, default=list)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
