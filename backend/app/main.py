"""FastAPI entry point: job API + serving the built frontend.

Endpoints
  POST /api/jobs                 upload a video (+ optional per-video answers) -> 202 {job_id}
  GET  /api/jobs/{id}            status / stage / progress / queue position
  GET  /api/jobs/{id}/video      normalised mp4 (HTTP range supported by FileResponse)
  GET  /api/jobs/{id}/frames     per-frame points for the overlay
  GET  /api/jobs/{id}/report     per-rep findings
  GET  /api/jobs/{id}/measurements  raw measurements (for inspection)
  POST /api/jobs/{id}/reassess   re-apply the CURRENT skill (and optional new answers), no video reprocessing
  GET  /api/skill                the skill the app is applying (criteria + SKILL.md)
"""
from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Annotated, Literal

from fastapi import FastAPI, File, Form, HTTPException, UploadFile, status
from fastapi import Request
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, Field

from . import jobs
from .skill import SKILL_DIR, load_skill

ROOT = Path(__file__).resolve().parents[2]
FRONTEND_DIST = ROOT / "frontend" / "dist"
MAX_UPLOAD_BYTES = int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024
ALLOWED_EXT = {".mp4", ".mov", ".webm", ".m4v"}
CHUNK = 1024 * 1024

app = FastAPI(title="Squat Check API", version="0.3.0")


@app.on_event("startup")
def _startup_sweep() -> None:
    jobs.sweep()


@app.middleware("http")
async def limit_upload(request: Request, call_next):
    """Refuse oversized uploads from the header, before the body is read (security review M1).

    Browsers always send Content-Length for FormData uploads, so a missing one is refused too.
    """
    if request.method == "POST" and request.url.path == "/api/jobs":
        cl = request.headers.get("content-length")
        if cl is None or not cl.isdigit() or int(cl) > MAX_UPLOAD_BYTES + 64 * 1024:
            mb = MAX_UPLOAD_BYTES // (1024 * 1024)
            return JSONResponse({"detail": f"This file is over {mb} MB (or its size is unknown). Please trim or compress it."}, status_code=413)
        try:
            jobs.check_capacity()
        except jobs.QueueFull:
            return JSONResponse({"detail": "The analyser is busy right now. Please try again in a few minutes."}, status_code=503)
    response = await call_next(request)
    response.headers.setdefault("X-Content-Type-Options", "nosniff")
    response.headers.setdefault("Referrer-Policy", "no-referrer")
    return response

BarPosition = Literal["low", "high", "unsure"]


class UserInputs(BaseModel):
    plates_kg: float | None = Field(default=None, ge=0, le=1000, description="Total plates added (kg), both sides")
    bar_position: BarPosition | None = None


class JobCreated(BaseModel):
    job_id: str


class JobStatus(BaseModel):
    state: Literal["uploading", "queued", "running", "done", "failed"]
    stage: str | None = None
    progress: float = 0.0
    error: str | None = None
    queue_position: int | None = None


def _dir(job_id: str) -> Path:
    try:
        return jobs.job_dir(job_id)
    except KeyError:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "No such analysis. It may have expired; please upload again.")


def _file(job_id: str, name: str) -> Path:
    p = _dir(job_id) / name
    if not p.exists():
        raise HTTPException(status.HTTP_409_CONFLICT, "Not ready yet: the analysis is still running or failed.")
    return p


@app.get("/api/health")
def health() -> dict:
    return {
        "status": "ok",
        "assessor": os.getenv("ASSESSOR", "rules"),
        "skill_found": SKILL_DIR.exists(),
    }


@app.post("/api/jobs", status_code=status.HTTP_202_ACCEPTED, response_model=JobCreated)
async def create_job(
    file: Annotated[UploadFile, File(description="Side-view squat video")],
    plates_kg: Annotated[float | None, Form()] = None,
    bar_position: Annotated[BarPosition | None, Form()] = None,
) -> JobCreated:
    ext = Path(file.filename or "").suffix.lower()
    if ext not in ALLOWED_EXT:
        raise HTTPException(status.HTTP_415_UNSUPPORTED_MEDIA_TYPE, "Please upload an MP4, MOV or WebM video.")
    inputs = UserInputs(plates_kg=plates_kg, bar_position=bar_position).model_dump()
    jobs.sweep()
    job_id, d = jobs.new_job(inputs)
    src = d / f"upload{ext}"  # server-chosen name: the client's filename is never used as a path
    size = 0
    try:
        with src.open("wb") as out:
            while chunk := await file.read(CHUNK):
                size += len(chunk)
                if size > MAX_UPLOAD_BYTES:
                    raise HTTPException(status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
                                        f"This file is over {MAX_UPLOAD_BYTES // (1024 * 1024)} MB. Please trim or compress it.")
                out.write(chunk)
    except HTTPException as e:
        jobs.discard(d)  # no folder left behind for a rejected upload
        raise
    if size == 0:
        jobs.discard(d)
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "The uploaded file is empty.")
    jobs.submit(job_id, src)
    return JobCreated(job_id=job_id)


@app.get("/api/jobs/{job_id}", response_model=JobStatus)
def job_status(job_id: str) -> JobStatus:
    _dir(job_id)
    return JobStatus(**jobs.read_status(job_id))


@app.get("/api/jobs/{job_id}/video")
def job_video(job_id: str) -> FileResponse:
    return FileResponse(_file(job_id, "video.mp4"), media_type="video/mp4")


def _json(job_id: str, name: str) -> dict:
    return json.loads(_file(job_id, name).read_text(encoding="utf-8"))


@app.get("/api/jobs/{job_id}/frames")
def job_frames(job_id: str) -> dict:
    return _json(job_id, "frames.json")


@app.get("/api/jobs/{job_id}/report")
def job_report(job_id: str) -> dict:
    return _json(job_id, "report.json")


@app.get("/api/jobs/{job_id}/measurements")
def job_measurements(job_id: str) -> dict:
    return _json(job_id, "measurements.json")


@app.post("/api/jobs/{job_id}/reassess")
def reassess(job_id: str, inputs: UserInputs | None = None) -> dict:
    """Re-apply the skill as it is NOW to the stored measurements. Used live when a rule is changed."""
    d = _dir(job_id)
    _file(job_id, "measurements.json")
    new_inputs = None
    if inputs is not None:
        new_inputs = inputs.model_dump()
        (d / "inputs.json").write_text(json.dumps(new_inputs), encoding="utf-8")
    return jobs.run_assessment(d, new_inputs)


@app.get("/api/skill")
def skill() -> dict:
    s = load_skill()
    md = s.pop("_skill_md")
    return {"criteria": s, "skill_md": md}


# Serve the built React app in production. Mounted last so /api routes win.
if FRONTEND_DIST.exists():
    app.mount("/", StaticFiles(directory=FRONTEND_DIST, html=True), name="frontend")
