"""Per-rep measurements for each criterion in the skill. Measures only - no pass/fail here.

Units are body-relative (femur, foot or torso lengths) so no pixel-to-cm assumption is needed.
Every measurement carries its provenance: observed (all inputs observed), estimated (any input
estimated / interpolated / proxy) or missing (an input had no value -> value None).
"""
from __future__ import annotations

import math

import numpy as np

RANK = {"observed": 0, "tracked": 0, "estimated": 1, "proxy": 1, "missing": 2}


def _pt(tr: dict, key: str, f: int):
    t = tr[key]
    return float(t["x"][f]), float(t["y"][f]), str(t["status"][f])


def _prov(*statuses: str) -> str:
    worst = max(statuses, key=lambda s: RANK.get(s, 2))
    return {0: "observed", 1: "estimated", 2: "missing"}[RANK.get(worst, 2)]


def _m(name, value, unit, prov, frame, fps, **extra):
    ok = value is not None and prov != "missing" and not (isinstance(value, float) and math.isnan(value))
    return {
        "name": name, "value": round(float(value), 3) if ok else None, "unit": unit,
        "provenance": prov if ok else "missing", "frame": int(frame), "time_s": round(frame / fps, 3), **extra,
    }


def _back_angle(sx, sy, hx, hy) -> float:
    """Angle of the shoulder-hip line to horizontal, degrees (90 = vertical torso)."""
    return math.degrees(math.atan2(abs(hy - sy), abs(sx - hx)))


def body_scales(tr: dict) -> dict:
    def med_len(a, b):
        d = np.hypot(tr[a]["x"] - tr[b]["x"], tr[a]["y"] - tr[b]["y"])
        ok = (tr[a]["status"] == "observed") & (tr[b]["status"] == "observed")
        d = d[ok] if ok.sum() >= 5 else d
        return float(np.nanmedian(d)) if np.isfinite(d).any() else float("nan")
    return {"femur_px": med_len("hip", "knee"), "foot_px": med_len("heel", "toe"), "torso_px": med_len("shoulder", "hip")}


def facing_sign(tr: dict) -> int:
    """+1 facing right, -1 facing left, 0 unknown (feet never located -> direction-based values become missing).

    Previously NaN silently became -1 (found in code review).
    """
    d = tr["toe"]["x"] - tr["heel"]["x"]
    if not np.isfinite(d).any():
        return 0
    med = float(np.nanmedian(d))
    return 1 if med > 0 else (-1 if med < 0 else 0)


def measure_rep(rep: dict, tr: dict, bar: dict, scales: dict, facing: int, fps: float, skill: dict) -> dict:
    b, s, e = rep["bottom_frame"], rep["start_frame"], rep["end_frame"]
    fem, foot, torso = scales["femur_px"], scales["foot_px"], scales["torso_px"]
    out: dict[str, dict] = {}
    if facing == 0:
        facing = float("nan")  # every direction-dependent value becomes NaN -> reported as missing

    # D1 depth: hip vs knee vertical at the bottom (positive = hip below knee)
    hx, hy, hs = _pt(tr, "hip", b); kx, ky, ks = _pt(tr, "knee", b)
    out["D1"] = _m("hip_minus_knee_vertical", (hy - ky) / fem, "femur_lengths", _prov(hs, ks), b, fps,
                   inputs={"hip": hs, "knee": ks},
                   note="Positive = hip joint centre below knee joint centre. Joint centres approximate the hip crease and top of patella.")

    # Midfoot and bar
    def midfoot(f):
        x1, y1, s1 = _pt(tr, "heel", f); x2, y2, s2 = _pt(tr, "toe", f)
        return (x1 + x2) / 2, _prov(s1, s2)
    bar_x, bar_y, bar_st = bar["x"], bar["y"], bar["status"]

    mx, ms = midfoot(b)
    out["B1"] = _m("bar_minus_midfoot_horizontal", facing * (bar_x[b] - mx) / foot, "foot_lengths",
                   _prov(str(bar_st[b]), ms), b, fps, inputs={"bar": str(bar_st[b]), "midfoot": ms},
                   note="Positive = bar forward of midfoot (toward the toes). At the bottom frame.")
    # Max offset over the rep. Only frames where BOTH bar and midfoot are finite count: a NaN in a
    # tuple makes max() return an arbitrary element (found in code review).
    offs = []
    for f in range(s, e + 1):
        m_x, m_st = midfoot(f)
        if np.isfinite(bar_x[f]) and np.isfinite(m_x):
            offs.append((abs(facing * (bar_x[f] - m_x) / foot), f, _prov(str(bar_st[f]), m_st)))
    if offs:
        v, f, p = max(offs, key=lambda o: o[0])
        out["B1"]["max_over_rep"] = {"value": round(float(v), 3), "frame": int(f), "time_s": round(f / fps, 3), "provenance": p}

    seg = slice(s, e + 1)
    bx = bar_x[seg]
    bad = np.isin(bar_st[seg], ["missing"]).mean()
    est = np.isin(bar_st[seg], ["estimated", "proxy"]).mean()
    rng = (np.nanmax(bx) - np.nanmin(bx)) / foot if np.isfinite(bx).any() else None
    out["B2"] = _m("bar_horizontal_range", rng, "foot_lengths",
                   "missing" if rng is None else ("estimated" if est > 0 or bar["method"] != "plate_hough" else "observed"),
                   b, fps, gap_fraction=round(float(bad + est), 3), bar_method=bar["method"])

    # A1 back angle at the bottom
    sx, sy, ss = _pt(tr, "shoulder", b)
    out["A1"] = _m("back_angle_deg", _back_angle(sx, sy, hx, hy), "degrees_from_horizontal", _prov(ss, hs), b, fps,
                   inputs={"shoulder": ss, "hip": hs})

    # K1 knee vs toe at the bottom (positive = knee ahead of toe)
    tx, ty, ts = _pt(tr, "toe", b)
    out["K1"] = _m("knee_minus_toe_horizontal", facing * (kx - tx) / foot, "foot_lengths", _prov(ks, ts), b, fps,
                   inputs={"knee": ks, "toe": ts})

    # F1 heel rise during the rep vs its standing baseline.
    # The pose model tilts the foot points as the knee travels forward: on the common sample the heel
    # point rose 11 px while the toe point sank 10 px into the floor; on the mirrored copy the heel
    # point rose 20 px. In both, the ankle did NOT rise. A real heel lift pivots the foot on its ball,
    # which must lift the ankle too, so heel rise only counts as far as the ankle confirms it
    # (frame by frame: min(heel rise, ankle rise)). This slightly under-reads a real lift.
    heel_y, heel_st = tr["heel"]["y"], tr["heel"]["status"]
    ank_y, ank_st = tr["ankle"]["y"], tr["ankle"]["status"]
    ends = [f for f in (s, e) if np.isfinite(heel_y[f]) and np.isfinite(ank_y[f])]
    if ends and (np.isfinite(heel_y[seg]) & np.isfinite(ank_y[seg])).any():
        base_h = float(np.median([heel_y[f] for f in ends])); base_a = float(np.median([ank_y[f] for f in ends]))
        raw_rise = base_h - heel_y[seg]
        confirmed = np.fmin(raw_rise, base_a - ank_y[seg])
        k = int(np.nanargmax(confirmed)); f_max = s + k
        prov = _prov(*[str(x) for x in heel_st[seg]], *[str(x) for x in ank_st[seg]])
        out["F1"] = _m("heel_rise", max(0.0, float(confirmed[k])) / foot, "foot_lengths", prov, f_max, fps,
                       raw_heel_rise=round(float(np.nanmax(raw_rise)) / foot, 3),
                       note="Heel rise from standing, counted only as far as the ankle also rises (filters foot-tilt artefacts).")
    else:
        out["F1"] = _m("heel_rise", None, "foot_lengths", "missing", b, fps)

    # H1 hip drive: back angle change over the first third of the hip's rise
    hip_y = tr["hip"]["y"]
    target = hip_y[b] - (hip_y[b] - np.nanmin(hip_y[b:e + 1])) / 3 if e > b else np.nan
    w = b
    while w < e and np.isfinite(hip_y[w]) and hip_y[w] > target:
        w += 1
    sx2, sy2, ss2 = _pt(tr, "shoulder", w); hx2, hy2, hs2 = _pt(tr, "hip", w)
    change = _back_angle(sx2, sy2, hx2, hy2) - _back_angle(sx, sy, hx, hy)
    out["H1"] = _m("back_angle_change_first_third_deg", change, "degrees", _prov(ss, hs, ss2, hs2), b, fps,
                   window_end_frame=int(w), window_end_s=round(w / fps, 3),
                   hip_horizontal_travel_femur=round(float(facing * (hx2 - hx) / fem), 3) if np.isfinite(hx2 - hx) else None,
                   note="Positive = torso became more vertical (chest rising first).")

    # T1 dwell at the bottom, using the band from the skill (an app assumption there)
    band = next(c for c in skill["criteria"] if c["id"] == "T1")["assumptions"]["band_femur_lengths"]
    lim = hip_y[b] - band * fem
    a = b
    while a > s and np.isfinite(hip_y[a - 1]) and hip_y[a - 1] >= lim:
        a -= 1
    z = b
    while z < e and np.isfinite(hip_y[z + 1]) and hip_y[z + 1] >= lim:
        z += 1
    out["T1"] = _m("bottom_dwell_s", (z - a + 1) / fps, "seconds", _prov(*[str(x) for x in tr["hip"]["status"][a:z + 1]]),
                   b, fps, from_frame=int(a), to_frame=int(z), band_femur_lengths=band)

    # G1 head pitch from ear->nose (positive = nose above ear = head tilted up). Not gaze.
    ex, ey, es = _pt(tr, "ear", b); nx, ny, ns = _pt(tr, "nose", b)
    pitch = math.degrees(math.atan2(ey - ny, facing * (nx - ex)))
    out["G1"] = _m("head_pitch_deg", pitch, "degrees", _prov(es, ns), b, fps, inputs={"ear": es, "nose": ns},
                   note="Head angle, not eye gaze.")

    # P1 bar height vs shoulder landmark (negative = bar above shoulder point). Indicator only.
    p1_val = (bar_y[b] - sy) / torso if bar["method"] == "plate_hough" else None
    out["P1"] = _m("bar_minus_shoulder_vertical", p1_val, "torso_lengths",
                   _prov(str(bar_st[b]), ss) if p1_val is not None else "missing", b, fps,
                   note="Indicator only; the scapula is not visible.")
    return out


def quality(rep: dict, tr: dict, scales: dict, frame_w: int, frame_h: int) -> dict:
    s, e = rep["start_frame"], rep["end_frame"]
    seg = slice(s, e + 1)
    hip_gap = np.abs(tr["hip"]["x"][seg] - tr["far_hip"]["x"][seg]) / scales["torso_px"]
    sh_gap = np.abs(tr["shoulder"]["x"][seg] - tr["far_shoulder"]["x"][seg]) / scales["torso_px"]
    margin = 0.01
    def inside(key):
        x, y = tr[key]["x"][seg], tr[key]["y"][seg]
        ok = (x > frame_w * margin) & (x < frame_w * (1 - margin)) & (y > frame_h * margin) & (y < frame_h * (1 - margin))
        return float(np.mean(ok & np.isfinite(x)))
    key_pts = ["shoulder", "hip", "knee", "ankle", "heel", "toe"]
    observed = {k: round(float(np.mean(tr[k]["status"][seg] == "observed")), 3) for k in key_pts + ["ear", "nose"]}
    # Camera level: the foot is flat on the floor when standing, so the heel->toe line at the start
    # and end of the rep should be horizontal. Measured: about -1 deg on level footage, -12 on a
    # copy rotated 12 deg.
    stand = [f for f in list(range(s, min(s + 5, e + 1))) + list(range(max(e - 4, s), e + 1))]
    hx, hy, tx, ty = (tr[k][c][stand] for k in ("heel", "toe") for c in ("x", "y"))
    ang = np.degrees(np.arctan2(ty - hy, np.abs(tx - hx)))
    tilt = float(np.nanmedian(ang)) if np.isfinite(ang).any() else None
    return {
        "camera_tilt_deg": round(tilt, 1) if tilt is not None else None,
        "thigh_length_px": round(float(scales["femur_px"]), 1) if np.isfinite(scales["femur_px"]) else None,
        "side_on_hip_gap_torso": round(float(np.nanmedian(hip_gap)), 3),
        "side_on_shoulder_gap_torso": round(float(np.nanmedian(sh_gap)), 3),
        "in_frame_fraction": {k: round(inside(k), 3) for k in ["toe", "heel", "nose"]},
        "observed_fraction": observed,
    }
