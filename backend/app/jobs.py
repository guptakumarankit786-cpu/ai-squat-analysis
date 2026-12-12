"""Job store: one folder per upload under DATA_DIR/jobs/<id>/, no database.

Analysis is CPU-heavy (~7x real time on a laptop CPU), so jobs run one at a time on a single
worker thread; extra uploads wait in a queue and report their position. Status lives in
status.json so finished jobs survive a restart (a job interrupted mid-run is marked failed).
"""
from __future__ import annotations

import json
import os
import re
import shutil
import time
import threading
import traceback
import uuid
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path

from .assess.rules import assess
from .assess.validate import validate
from .pipeline.run import analyse
from .pipeline.video import PipelineError
from .skill import load_skill

ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = Path(os.getenv("DATA_DIR", ROOT / "data"))
JOBS_DIR = DATA_DIR / "jobs"
JOB_ID_RE = re.compile(r"^[0-9a-f]{32}$")
RETENTION_S = float(os.getenv("JOB_RETENTION_HOURS", "24")) * 3600  # videos are of people: don't keep them
MAX_QUEUE = int(os.getenv("MAX_QUEUE", "5"))


class QueueFull(Exception):
    pass

_pool = ThreadPoolExecutor(max_workers=1, thread_name_prefix="analysis")
_lock = threading.Lock()
_queue: list[str] = []
_active: set[str] = set()  # jobs queued or running in THIS process (a restart empties it)


def job_dir(job_id: str) -> Path:
    """Only accept our own id format, so a crafted id can't reach outside JOBS_DIR."""
    if not JOB_ID_RE.match(job_id):
        raise KeyError(job_id)
    d = JOBS_DIR / job_id
    if not d.is_dir():
        raise KeyError(job_id)
    return d


def _write_status(d: Path, **kw) -> None:
    p = d / "status.json"
    cur = json.loads(p.read_text(encoding="utf-8")) if p.exists() else {}
    cur.update(kw)
    tmp = d / "status.json.tmp"
    tmp.write_text(json.dumps(cur), encoding="utf-8")
    tmp.replace(p)


def read_status(job_id: str) -> dict:
    d = job_dir(job_id)
    st = json.loads((d / "status.json").read_text(encoding="utf-8"))
    with _lock:
        if job_id in _queue and st.get("state") == "queued":
            st["queue_position"] = _queue.index(job_id)
        active = job_id in _active
    if st.get("state") in ("queued", "running") and not active:
        st.update(state="failed", error="The server restarted while this video was being analysed. Please upload it again.")
    return st


def sweep() -> int:
    """Delete job folders older than the retention period (security review M2). Returns how many."""
    if not JOBS_DIR.exists():
        return 0
    cutoff, n = time.time() - RETENTION_S, 0
    for d in JOBS_DIR.iterdir():
        with _lock:
            busy = d.name in _active
        if JOB_ID_RE.match(d.name) and not busy and d.stat().st_mtime < cutoff:
            shutil.rmtree(d, ignore_errors=True)
            n += 1
    return n


def check_capacity() -> None:
    """Refuse new uploads when the queue is full, before the file is saved (security review M3)."""
    with _lock:
        if len(_queue) >= MAX_QUEUE:
            raise QueueFull


def discard(d: Path) -> None:
    shutil.rmtree(d, ignore_errors=True)


def new_job(user_inputs: dict) -> tuple[str, Path]:
    job_id = uuid.uuid4().hex
    d = JOBS_DIR / job_id
    d.mkdir(parents=True)
    (d / "inputs.json").write_text(json.dumps(user_inputs), encoding="utf-8")
    _write_status(d, state="uploading", stage="uploading", progress=0.0, error=None)
    return job_id, d


def run_assessment(d: Path, user_inputs: dict | None = None) -> dict:
    """Apply the CURRENT skill to stored measurements (also used by re-assess: no video reprocessing)."""
    skill = load_skill()
    measurements = json.loads((d / "measurements.json").read_text(encoding="utf-8"))
    if user_inputs is None:
        user_inputs = json.loads((d / "inputs.json").read_text(encoding="utf-8"))
    report = assess(measurements, skill, user_inputs)
    errors = validate(report, measurements, skill)
    report["validation"] = {"passed": not errors, "errors": errors}
    (d / "report.json").write_text(json.dumps(report, indent=2), encoding="utf-8")
    return report


def _run(job_id: str, src: Path) -> None:
    d = JOBS_DIR / job_id
    with _lock:
        if job_id in _queue:
            _queue.remove(job_id)
    _write_status(d, state="running", stage="starting", progress=0.01)
    try:
        analyse(src, d, load_skill(), lambda stage, frac: _write_status(d, stage=stage, progress=round(frac, 3)))
        _write_status(d, stage="assessing against the skill", progress=0.97)
        run_assessment(d)
        _write_status(d, state="done", stage="done", progress=1.0)
    except PipelineError as e:
        (d / "video.mp4").unlink(missing_ok=True)
        _write_status(d, state="failed", error=str(e))
    except Exception:  # noqa: BLE001 - never leak a traceback to the user, keep it on disk
        (d / "error.log").write_text(traceback.format_exc(), encoding="utf-8")
        (d / "video.mp4").unlink(missing_ok=True)
        _write_status(d, state="failed", error="Something went wrong while analysing this video. Please try another clip.")
    finally:
        src.unlink(missing_ok=True)  # keep only the normalised copy
        with _lock:
            _active.discard(job_id)


def submit(job_id: str, src: Path) -> None:
    with _lock:
        _queue.append(job_id)
        _active.add(job_id)
    _write_status(JOBS_DIR / job_id, state="queued", stage="waiting for a free analyser", progress=0.0)
    _pool.submit(_run, job_id, src)
