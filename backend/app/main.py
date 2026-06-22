"""FastAPI-App – Komposition, Lifespan, Static, CORS."""

from __future__ import annotations

import os
from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from . import __version__
from .config import settings
from .database import SessionLocal, init_db
from .services.benchmark import ensure_active_profile
from .services.browser import browser_manager


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    async with SessionLocal() as session:
        await ensure_active_profile(session)
    if not settings.mock_mode and not settings.disable_browser:
        await browser_manager.start()
    app.state.browser_ready = browser_manager.available
    try:
        yield
    finally:
        await browser_manager.stop()


app = FastAPI(
    title="SiteScan API",
    version=__version__,
    description="60-Sekunden Website-Audit & Conversion-Roast.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=False,
    allow_methods=["*"],
    allow_headers=["*"],
)

os.makedirs(settings.screenshot_dir, exist_ok=True)
app.mount("/screenshots", StaticFiles(directory=settings.screenshot_dir), name="screenshots")

from .api.routes import public_router, router as api_router  # noqa: E402  (nach App-Init)

app.include_router(api_router)
app.include_router(public_router)


@app.get("/healthz")
async def healthz() -> dict:
    return {
        "status": "ok",
        "version": __version__,
        "mock_mode": settings.mock_mode,
        "browser_ready": browser_manager.available,
    }


@app.get("/")
async def root() -> dict:
    return {
        "name": "SiteScan API",
        "version": __version__,
        "docs": "/docs",
        "health": "/healthz",
    }
