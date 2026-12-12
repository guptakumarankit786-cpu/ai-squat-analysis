"""Pose extraction with MediaPipe Tasks PoseLandmarker (the legacy mp.solutions API is gone in 0.10.35).

Every point gets a status per frame:
  observed  - detected and visibility >= confidence floor
  estimated - detected but low visibility (model-inferred), or interpolated across a short gap
  missing   - no usable value
"""
from __future__ import annotations

from pathlib import Path

import mediapipe as mp
import numpy as np
from mediapipe.tasks import python as mp_python
from mediapipe.tasks.python import vision
from scipy.signal import savgol_filter

LANDMARK_IDS = {
    "nose": 0,
    "left_ear": 7, "right_ear": 8,
    "left_shoulder": 11, "right_shoulder": 12,
    "left_hip": 23, "right_hip": 24,
    "left_knee": 25, "right_knee": 26,
    "left_ankle": 27, "right_ankle": 28,
    "left_heel": 29, "right_heel": 30,
    "left_toe": 31, "right_toe": 32,  # MediaPipe "foot_index"
}
SIDE_POINTS = ["ear", "shoulder", "hip", "knee", "ankle", "heel", "toe"]
MAX_INTERP_GAP = 6  # frames (0.2 s at 30 fps) - pipeline parameter, not a document rule

OBSERVED, ESTIMATED, MISSING = "observed", "estimated", "missing"


class PoseTracker:
    """Wraps PoseLandmarker in VIDEO mode; call `process(rgb, ts_ms)` once per frame."""

    def __init__(self, model_path: Path):
        opts = vision.PoseLandmarkerOptions(
            base_options=mp_python.BaseOptions(model_asset_path=str(model_path)),
            running_mode=vision.RunningMode.VIDEO,
            num_poses=1,
        )
        self._lm = vision.PoseLandmarker.create_from_options(opts)
        self.raw: list[dict | None] = []

    def process(self, rgb: np.ndarray, ts_ms: int) -> dict | None:
        h, w = rgb.shape[:2]
        res = self._lm.detect_for_video(mp.Image(image_format=mp.ImageFormat.SRGB, data=rgb), ts_ms)
        if not res.pose_landmarks:
            self.raw.append(None)
            return None
        lms = res.pose_landmarks[0]
        pts = {name: (lms[i].x * w, lms[i].y * h, float(lms[i].visibility or 0.0)) for name, i in LANDMARK_IDS.items()}
        self.raw.append(pts)
        return pts

    def close(self) -> None:
        self._lm.close()


def _series(raw: list[dict | None], name: str) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    n = len(raw)
    x = np.full(n, np.nan); y = np.full(n, np.nan); v = np.zeros(n)
    for i, p in enumerate(raw):
        if p is not None:
            x[i], y[i], v[i] = p[name]
    return x, y, v


def _fill_and_smooth(x: np.ndarray, y: np.ndarray, detected: np.ndarray):
    """Interpolate short gaps, smooth, and return (x, y, interpolated_mask)."""
    n = len(x)
    idx = np.arange(n)
    interp = np.zeros(n, bool)
    if detected.sum() < 2:
        return x, y, interp
    xi = np.interp(idx, idx[detected], x[detected])
    yi = np.interp(idx, idx[detected], y[detected])
    # mark gaps: short ones become estimated, long ones (and leading/trailing) stay missing
    gap = ~detected
    i = 0
    keep = detected.copy()
    while i < n:
        if gap[i]:
            j = i
            while j < n and gap[j]:
                j += 1
            inside = i > 0 and j < n
            if inside and (j - i) <= MAX_INTERP_GAP:
                keep[i:j] = True
                interp[i:j] = True
            i = j
        else:
            i += 1
    win = min(9, n if n % 2 == 1 else n - 1)
    if win >= 5:
        xi = savgol_filter(xi, win, 2)
        yi = savgol_filter(yi, win, 2)
    xi[~keep] = np.nan
    yi[~keep] = np.nan
    return xi, yi, interp


def build_tracks(raw: list[dict | None], confidence_floor: float) -> dict:
    """Pick the camera-facing side and return smoothed tracks with per-frame status."""
    detected = np.array([p is not None for p in raw])
    side_vis = {}
    for side in ("left", "right"):
        vs = [_series(raw, f"{side}_{pt}")[2][detected].mean() if detected.any() else 0.0 for pt in SIDE_POINTS]
        side_vis[side] = float(np.mean(vs))
    side = max(side_vis, key=side_vis.get)
    other = "right" if side == "left" else "left"

    tracks: dict[str, dict] = {}
    names = {pt: f"{side}_{pt}" for pt in SIDE_POINTS}
    names["nose"] = "nose"
    names["far_hip"] = f"{other}_hip"
    names["far_shoulder"] = f"{other}_shoulder"
    for key, lname in names.items():
        x, y, v = _series(raw, lname)
        xs, ys, interp = _fill_and_smooth(x, y, detected)
        status = np.where(np.isnan(xs), MISSING, np.where(interp | (v < confidence_floor), ESTIMATED, OBSERVED))
        tracks[key] = {"x": xs, "y": ys, "vis": v, "status": status}
    return {
        "side": side,
        "side_visibility": side_vis,
        "detected_fraction": float(detected.mean()) if len(detected) else 0.0,
        "tracks": tracks,
    }
