"""FastAPI entry point.

Phase 0: health check + serving the built frontend. Job endpoints come in later phases.
"""
from __future__ import annotations

import os
from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT / "frontend" / "dist"
SKILL_DIR = ROOT / "skill" / "squat-standard"

app = FastAPI(title="Squat Check API")


@app.get("/api/health")
def health() -> dict:
    assessor = os.getenv("ASSESSOR", "rules")  # "rules" (free, default) or "claude"
    return {
        "status": "ok",
        "assessor": assessor,
        "claude_key_present": bool(os.getenv("ANTHROPIC_API_KEY")),
        "skill_found": SKILL_DIR.exists(),
    }


# Serve the built React app in production. Mounted last so /api routes win.
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
