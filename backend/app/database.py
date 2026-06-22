"""Async-SQLAlchemy-Setup (SQLite + WAL fuer v1, Migrationspfad zu Postgres trivial)."""

from __future__ import annotations

import os
from collections.abc import AsyncIterator
from pathlib import Path

from sqlalchemy.ext.asyncio import AsyncSession, async_sessionmaker, create_async_engine
from sqlalchemy.orm import DeclarativeBase

from .config import settings


class Base(DeclarativeBase):
    pass


def _ensure_sqlite_dir(url: str) -> None:
    """Legt den Ordner fuer eine SQLite-Datei an, falls noetig."""
    marker = "sqlite+aiosqlite:///"
    if url.startswith(marker):
        rel = url[len(marker):]
        if rel and rel != ":memory:":
            Path(rel).resolve().parent.mkdir(parents=True, exist_ok=True)


_ensure_sqlite_dir(settings.database_url)

engine = create_async_engine(settings.database_url, future=True, echo=False)
SessionLocal = async_sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


async def init_db() -> None:
    """Erstellt das Schema und aktiviert WAL fuer SQLite."""
    from . import models  # noqa: F401  (Modelle registrieren)

    async with engine.begin() as conn:
        if engine.url.get_backend_name().startswith("sqlite"):
            from sqlalchemy import text

            await conn.execute(text("PRAGMA journal_mode=WAL"))
            await conn.execute(text("PRAGMA busy_timeout=5000"))
        await conn.run_sync(Base.metadata.create_all)

    os.makedirs(settings.screenshot_dir, exist_ok=True)


async def get_session() -> AsyncIterator[AsyncSession]:
    async with SessionLocal() as session:
        yield session
