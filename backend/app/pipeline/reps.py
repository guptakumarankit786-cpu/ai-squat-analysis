"""Find repetitions from the hip's vertical position (image y grows downward, so a squat bottom is a peak)."""
from __future__ import annotations

import numpy as np
from scipy.signal import find_peaks

MIN_DEPTH_FEMUR = 0.3    # a dip must be at least 0.3 thigh lengths to count as a rep (pipeline parameter)
STAND_FRACTION = 0.10    # "standing" = within 10% of the dip from the top (pipeline parameter)
MIN_REP_S = 0.8          # down-and-up faster than this is tracking noise, not a loaded squat (pipeline parameter)
MIN_USABLE = 0.6         # hip and knee must be usable (not missing) in 60% of the rep's frames


def find_reps(hip_y: np.ndarray, femur_px: float, fps: float, usable: np.ndarray | None = None) -> list[dict]:
    """Return reps; candidates that are too short or have too little usable data are dropped
    and reported under `rejected` on the first rep-list entry's caller via `find_reps.rejected`."""
    find_reps.rejected = []
    y = hip_y.copy()
    valid = ~np.isnan(y)
    if valid.sum() < fps:  # less than a second of hip data
        return []
    idx = np.arange(len(y))
    y = np.interp(idx, idx[valid], y[valid])
    peaks, _ = find_peaks(y, prominence=MIN_DEPTH_FEMUR * femur_px, distance=max(1, int(0.5 * fps)))
    reps = []
    for k, b in enumerate(peaks):
        lo = peaks[k - 1] if k > 0 else 0
        hi = peaks[k + 1] if k + 1 < len(peaks) else len(y) - 1
        top_before = y[lo:b + 1].min()
        top_after = y[b:hi + 1].min()
        thr_before = top_before + STAND_FRACTION * (y[b] - top_before)
        thr_after = top_after + STAND_FRACTION * (y[b] - top_after)
        start = b
        while start > lo and y[start] > thr_before:
            start -= 1
        end = b
        while end < hi and y[end] > thr_after:
            end += 1
        complete = (y[start] <= thr_before) and (y[end] <= thr_after)
        dur = (end - start) / fps
        use = float(usable[start:end + 1].mean()) if usable is not None else 1.0
        if dur < MIN_REP_S or use < MIN_USABLE:
            find_reps.rejected.append({"bottom_s": round(b / fps, 3), "duration_s": round(dur, 3),
                                       "usable_fraction": round(use, 3),
                                       "reason": "too short" if dur < MIN_REP_S else "too little usable hip/knee data"})
            continue
        reps.append({
            "rep": len(reps) + 1,
            "start_frame": int(start), "bottom_frame": int(b), "end_frame": int(end),
            "start_s": round(start / fps, 3), "bottom_s": round(b / fps, 3), "end_s": round(end / fps, 3),
            "complete": bool(complete),
            "hip_drop_femur": round(float((y[b] - min(top_before, top_after)) / femur_px), 3),
        })
    return reps
