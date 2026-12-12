"""Barbell tracking from the side: find the plate as a circle near the shoulder.

Per frame: Hough circle search in a window around the (raw) shoulder point, sized relative to
torso length, picking the candidate closest to the last accepted position. Afterwards: short gaps
are interpolated (estimated); if the plate was found in too few frames, the whole track falls back
to the shoulder landmark as a labelled proxy.
All numbers here are pipeline parameters (app choices), not document rules.
"""
from __future__ import annotations

import cv2
import numpy as np
from scipy.signal import savgol_filter

TRACKED, ESTIMATED, PROXY, MISSING = "tracked", "estimated", "proxy", "missing"
MIN_DETECTION_FRACTION = 0.5
MAX_INTERP_GAP = 6
REACQUIRE_AFTER = 15  # frames without a plate before re-searching near the shoulder


class BarTracker:
    def __init__(self):
        self.raw: list[tuple[float, float, float] | None] = []
        self._last: tuple[float, float] | None = None
        self._torso_hist: list[float] = []
        self._radii: list[float] = []
        self._misses = 0

    def process(self, gray: np.ndarray, pose_pts: dict | None, side: str | None) -> None:
        before = len(self.raw)
        self._process(gray, pose_pts, side)
        self._misses = self._misses + 1 if self.raw[before] is None else 0

    def _process(self, gray: np.ndarray, pose_pts: dict | None, side: str | None) -> None:
        if pose_pts is None:
            self.raw.append(None)
            return
        # Use whichever shoulder/hip pair the model is more confident about (side not known yet).
        best = None
        for s in ([side] if side else ["left", "right"]):
            sh, hp = pose_pts[f"{s}_shoulder"], pose_pts[f"{s}_hip"]
            score = sh[2] + hp[2]
            if best is None or score > best[0]:
                best = (score, sh, hp)
        _, sh, hp = best
        torso = float(np.hypot(sh[0] - hp[0], sh[1] - hp[1]))
        if torso < 10:
            self.raw.append(None)
            return
        self._torso_hist.append(torso)
        torso = float(np.median(self._torso_hist[-30:]))

        # After ~0.5 s without the plate, forget the last position and re-acquire near the shoulder;
        # otherwise the tracker could never recover (found in code review).
        if self._misses >= REACQUIRE_AFTER:
            self._last = None
        cx, cy = (self._last if self._last else (sh[0], sh[1]))
        half = int(1.2 * torso)
        h, w = gray.shape
        x0, y0 = max(0, int(cx - half)), max(0, int(cy - half))
        x1, y1 = min(w, int(cx + half)), min(h, int(cy + half))
        roi = cv2.medianBlur(gray[y0:y1, x0:x1], 5)
        if roi.size == 0:
            self.raw.append(None)
            return
        circles = cv2.HoughCircles(
            roi, cv2.HOUGH_GRADIENT, dp=1.2, minDist=torso * 0.5,
            param1=100, param2=45,
            minRadius=int(0.25 * torso), maxRadius=int(0.8 * torso),
        )
        if circles is None:
            self.raw.append(None)
            return
        # OpenCV returns candidates strongest-first. Take the strongest one that is consistent with
        # where the bar was (or, at the start, near the shoulder) and with the plate size seen so far.
        # (First version picked the candidate *closest* to the reference point and locked onto
        # background circles - caught by checking the overlay images.)
        ref = self._last if self._last else (sh[0], sh[1])
        gate = 0.5 * torso if self._last else 1.0 * torso
        r_med = float(np.median(self._radii[-30:])) if self._radii else None
        pick = None
        for x, y, r in circles[0]:
            x, y = x + x0, y + y0
            if np.hypot(x - ref[0], y - ref[1]) > gate:
                continue
            if r_med and abs(r - r_med) > 0.3 * r_med:
                continue
            pick = (float(x), float(y), float(r))
            break
        if pick is None:
            self.raw.append(None)
            return
        self._last = (pick[0], pick[1])
        self._radii.append(pick[2])
        self.raw.append(pick)


# A barbell on the back sits close to the shoulder horizontally. Measured: 0.08-0.11 torso lengths on
# good footage; 0.94 on the dark/noisy copy, where the tracker locked onto something else.
MAX_BAR_SHOULDER_DX_TORSO = 0.4


def shoulder_proxy(shoulder_track: dict, frac: float, note: str) -> dict:
    status = np.where(np.isnan(shoulder_track["x"]), MISSING, PROXY)
    return {"method": "shoulder_proxy", "detection_fraction": frac,
            "x": shoulder_track["x"].copy(), "y": shoulder_track["y"].copy(),
            "r": np.full(len(shoulder_track["x"]), np.nan), "radius_px": None, "status": status, "note": note}


def check_plausible(bar_res: dict, shoulder_track: dict, torso_px: float) -> dict:
    """Reject a plate track that doesn't stay with the lifter's shoulder."""
    if bar_res["method"] != "plate_hough" or not np.isfinite(torso_px) or torso_px <= 0:
        return bar_res
    dx = np.abs(bar_res["x"] - shoulder_track["x"]) / torso_px
    if not np.isfinite(dx).any():
        return bar_res
    med = float(np.nanmedian(dx))
    if med > MAX_BAR_SHOULDER_DX_TORSO:
        return shoulder_proxy(shoulder_track, bar_res["detection_fraction"],
                              f"The circle tracked as the plate stayed {med:.2f} torso lengths from the shoulder "
                              f"(limit {MAX_BAR_SHOULDER_DX_TORSO}), so it was probably not the plate. Bar position is "
                              "estimated from the shoulder instead and bar criteria can't be judged.")
    return bar_res


def build_bar_track(raw: list, shoulder_track: dict) -> dict:
    n = len(raw)
    found = np.array([p is not None for p in raw])
    frac = float(found.mean()) if n else 0.0
    if frac < MIN_DETECTION_FRACTION:
        return shoulder_proxy(shoulder_track, frac,
                              f"Plate found in only {frac:.0%} of frames; bar position is estimated from the shoulder landmark.")
    x = np.array([p[0] if p else np.nan for p in raw])
    y = np.array([p[1] if p else np.nan for p in raw])
    r = np.array([p[2] if p else np.nan for p in raw])
    idx = np.arange(n)
    xi = np.interp(idx, idx[found], x[found])
    yi = np.interp(idx, idx[found], y[found])
    keep = found.copy()
    status = np.where(found, TRACKED, MISSING).astype(object)
    i = 0
    while i < n:
        if not found[i]:
            j = i
            while j < n and not found[j]:
                j += 1
            if i > 0 and j < n and (j - i) <= MAX_INTERP_GAP:
                keep[i:j] = True
                status[i:j] = ESTIMATED
            i = j
        else:
            i += 1
    if n >= 7:
        xi = savgol_filter(xi, 7, 2)
        yi = savgol_filter(yi, 7, 2)
    xi[~keep] = np.nan
    yi[~keep] = np.nan
    return {
        "method": "plate_hough",
        "detection_fraction": frac,
        "x": xi, "y": yi,
        "r": np.where(keep, np.interp(idx, idx[found], r[found]), np.nan),
        "radius_px": float(np.nanmedian(r)),
        "status": status.astype(str),
        "note": f"Plate detected in {frac:.0%} of frames; short gaps interpolated.",
    }
