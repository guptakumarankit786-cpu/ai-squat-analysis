"""Run the full measurement pipeline on one video and write the job outputs.

Outputs in job_dir:
  video.mp4          normalised, browser-playable video the overlays are drawn on
  frames.json        per-frame points + bar for the synced overlay
  measurements.json  video quality, body scales, reps and per-rep measurements
"""
from __future__ import annotations

import json
import math
from pathlib import Path
from typing import Callable

import cv2
import numpy as np

from .bar import BarTracker, build_bar_track, check_plausible
from .measure import body_scales, facing_sign, measure_rep, quality
from .pose import PoseTracker, build_tracks
from .reps import find_reps
from .video import PipelineError, normalise, probe

import os

# POSE_MODEL=full (faster) or heavy (more accurate). Default decided by the speed/accuracy check.
MODEL_PATH = Path(__file__).resolve().parents[2] / "models" / f"pose_landmarker_{os.getenv('POSE_MODEL', 'heavy')}.task"
MAX_DURATION_S = 60
MAX_PIXELS = 4096 * 4096

Progress = Callable[[str, float], None]


def _clean(o):
    """Make numpy/NaN values JSON-safe."""
    if isinstance(o, dict):
        return {k: _clean(v) for k, v in o.items()}
    if isinstance(o, (list, tuple)):
        return [_clean(v) for v in o]
    if isinstance(o, (np.floating, float)):
        f = float(o)
        return None if math.isnan(f) or math.isinf(f) else f
    if isinstance(o, np.integer):
        return int(o)
    if isinstance(o, np.bool_):
        return bool(o)
    if isinstance(o, np.ndarray):
        return _clean(o.tolist())
    return o


def mark_plate_occlusion(tr: dict, bar_res: dict) -> dict:
    """Downgrade points that sit inside the plate disk from observed to estimated.

    MediaPipe reports high visibility for shoulder/ear/nose even when the plate covers them
    (seen on the common sample), so visibility alone can't be trusted there.
    """
    if bar_res["method"] != "plate_hough":
        # Plate not located: in a side view it usually covers the shoulder and head, and MediaPipe's
        # visibility can't be trusted there (D24), so treat those points as estimated (D34).
        for key in ("shoulder", "ear", "nose", "far_shoulder"):
            if key in tr:
                tr[key]["status"] = np.where(tr[key]["status"] == "observed", "estimated", tr[key]["status"])
        return {}
    bx, by, br = bar_res["x"], bar_res["y"], bar_res["r"]
    frac = {}
    for key, t in tr.items():
        d = np.hypot(t["x"] - bx, t["y"] - by)
        inside = np.isfinite(d) & (d < 0.95 * br)
        t["status"] = np.where(inside & (t["status"] == "observed"), "estimated", t["status"])
        t["occluded_by_plate"] = inside
        frac[key] = round(float(inside.mean()), 3)
    return frac


def analyse(src: Path, job_dir: Path, skill: dict, progress: Progress = lambda stage, frac: None) -> dict:
    job_dir.mkdir(parents=True, exist_ok=True)
    progress("checking", 0.02)
    info_in = probe(src)
    if info_in.width * info_in.height > MAX_PIXELS:
        raise PipelineError("This video's resolution is too high. Please export it at 4K or lower.")
    # WebM / variable-frame-rate files often report 0 frames to OpenCV, so only trust the
    # source duration when it's known; otherwise check after normalising (found in code review).
    if info_in.frames > 0 and info_in.fps > 0 and info_in.duration_s > MAX_DURATION_S + 0.5:
        raise PipelineError(f"This video is {info_in.duration_s:.0f} s long. Please trim it to {MAX_DURATION_S} s or less.")

    progress("normalising", 0.05)
    out_video = job_dir / "video.mp4"
    info = normalise(src, out_video, max_s=MAX_DURATION_S + 1)
    if info.duration_s > MAX_DURATION_S + 0.5:
        raise PipelineError(f"This video is {info.duration_s:.0f} s long. Please trim it to {MAX_DURATION_S} s or less.")
    if info.duration_s < 1.0:
        raise PipelineError("This video is too short to contain a squat.")

    progress("finding the lifter", 0.10)
    floor = float(skill["confidence_floor"]["value"])
    pose = PoseTracker(MODEL_PATH)
    bar = BarTracker()
    cap = cv2.VideoCapture(str(out_video))
    i = 0
    try:
        while True:
            ok, frame = cap.read()
            if not ok:
                break
            rgb = cv2.cvtColor(frame, cv2.COLOR_BGR2RGB)
            pts = pose.process(rgb, int(i * 1000 / info.fps))
            bar.process(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), pts, None)
            i += 1
            if i % 15 == 0:
                progress("tracking body and bar", 0.10 + 0.70 * i / max(1, info.frames))
    finally:
        cap.release()
        pose.close()

    n = len(pose.raw)
    progress("counting reps", 0.85)
    pose_res = build_tracks(pose.raw, floor)
    if pose_res["detected_fraction"] < 0.5:
        raise PipelineError("We couldn't find a person in most of this video. Make sure the whole body is visible and well lit.")
    tr = pose_res["tracks"]
    bar_res = build_bar_track(bar.raw, tr["shoulder"])
    bar_res = check_plausible(bar_res, tr["shoulder"], body_scales(tr)["torso_px"])
    occluded = mark_plate_occlusion(tr, bar_res)
    scales = body_scales(tr)
    facing = facing_sign(tr)
    # "usable" = model is confident about both hip and knee (estimated-by-interpolation or low
    # visibility don't count), so noisy tracking can't create reps.
    usable = (tr["hip"]["vis"] >= floor) & (tr["knee"]["vis"] >= floor)
    reps = find_reps(tr["hip"]["y"], scales["femur_px"], info.fps, usable)
    rejected = find_reps.rejected

    progress("measuring", 0.92)
    for rep in reps:
        rep["quality"] = quality(rep, tr, scales, info.width, info.height)
        rep["measurements"] = measure_rep(rep, tr, bar_res, scales, facing, info.fps, skill)

    measurements = {
        "skill_version": skill["version"], "skill_sha256": skill["_sha256"],
        "video": {"frames": n, "fps": info.fps, "width": info.width, "height": info.height,
                  "duration_s": round(n / info.fps, 3),
                  "source": {"width": info_in.width, "height": info_in.height, "fps": info_in.fps}},
        "pose": {"model": MODEL_PATH.name, "side": pose_res["side"], "side_visibility": pose_res["side_visibility"],
                 "detected_fraction": pose_res["detected_fraction"], "confidence_floor": floor},
        "facing": {1: "right", -1: "left"}.get(facing, "unknown"),
        "scales_px": scales,
        "bar": {k: bar_res[k] for k in ("method", "detection_fraction", "radius_px", "note")},
        "occluded_by_plate_fraction": occluded,
        "rejected_rep_candidates": rejected,
        "video_quality": {
            "in_frame_fraction": {k: round(float(np.mean(np.isfinite(tr[k]["x"]) & (tr[k]["x"] > 0) & (tr[k]["x"] < info.width)
                                                         & (tr[k]["y"] > 0) & (tr[k]["y"] < info.height))), 3)
                                  for k in ("toe", "heel", "ankle", "knee", "hip", "nose")},
            "confident_fraction": {k: round(float(np.mean(tr[k]["vis"] >= floor)), 3)
                                   for k in ("toe", "heel", "ankle", "knee", "hip", "shoulder")},
        },
        "reps": reps,
    }
    frames = {
        "fps": info.fps, "width": info.width, "height": info.height,
        "points": {k: {"x": np.round(v["x"], 1), "y": np.round(v["y"], 1), "status": v["status"]}
                   for k, v in tr.items() if not k.startswith("far_")},
        "bar": {"x": np.round(bar_res["x"], 1), "y": np.round(bar_res["y"], 1), "status": bar_res["status"]},
    }
    (job_dir / "measurements.json").write_text(json.dumps(_clean(measurements), indent=2), encoding="utf-8")
    (job_dir / "frames.json").write_text(json.dumps(_clean(frames)), encoding="utf-8")
    progress("measured", 0.95)
    return _clean(measurements)
