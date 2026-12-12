"""Free, deterministic assessor: applies the skill (criteria.json) to the measurements.

Every threshold, page number, cue and quote is read from the skill at call time, so editing
criteria.json changes the verdicts with no code change. This file holds only the *shape* of each
rule (which measurement, which comparison); the numbers live in the skill.

Results: "meets" | "does_not_meet" | "cannot_assess".
"""
from __future__ import annotations

from datetime import datetime, timezone

RESULTS = ("meets", "does_not_meet", "cannot_assess")

# Measured in Phase 2 by zooming the bottom frame of the common sample: the tracked plate centre sat
# 15-20 px (about 0.2 foot lengths) from the true hub. Used only to label uncertainty, never verdicts.
BAR_CENTRE_ERROR_FOOT = 0.2


def _crit(skill: dict) -> dict[str, dict]:
    return {c["id"]: c for c in skill["criteria"]}


def _fmt(v: float | None, unit: str) -> str:
    if v is None:
        return "not measured"
    short = {"femur_lengths": "thigh lengths", "foot_lengths": "foot lengths", "torso_lengths": "torso lengths",
             "degrees_from_horizontal": "°", "degrees": "°", "seconds": "s"}.get(unit, unit)
    return f"{v:+.2f} {short}" if short not in ("°", "s") else f"{v:.1f}{short}" if short == "°" else f"{v:.2f} {short}"


def _close(value: float, limit: float, frac: float = 0.2) -> bool:
    """Within 20% of the limit -> the verdict could flip with small measurement error."""
    return abs(value - limit) <= frac * abs(limit)


def _judge(cid: str, c: dict, m: dict, user: dict) -> tuple[str, str, dict, list[str]]:
    """Return (result, explanation, threshold, uncertainty reasons) for one criterion."""
    a = c["assumptions"]
    v, prov = m.get("value"), m.get("provenance")
    why: list[str] = []
    if "app_assumption" in str(a.get("origin", "")):
        why.append("The pass/fail number is an app assumption; the document gives no number for this.")

    def blocked(extra: str = "") -> str | None:
        if v is None or prov == "missing":
            return "A body point needed for this was not found in the decisive frame." + extra
        if prov == "estimated":
            hidden = [k for k, s in (m.get("inputs") or {}).items() if s != "observed"]
            who = f" ({', '.join(hidden)})" if hidden else ""
            return (f"A body point needed for this{who} was hidden or uncertain in the decisive frame "
                    f"(for example behind the plate), so the measured value isn't reliable enough to judge.")
        return None

    if cid == "D1":
        band = a["uncertainty_band_femur_lengths"]
        thr = {"text": f"hip below knee by more than {band} thigh lengths (uncertainty band)", "value": band, "unit": "femur_lengths"}
        if (b := blocked()):
            return "cannot_assess", b, thr, why
        if v > band:
            return "meets", f"At the bottom the hip is {v:.2f} thigh lengths below the knee, clearly past the band.", thr, why
        if v < -band:
            return "does_not_meet", f"At the bottom the hip stays {abs(v):.2f} thigh lengths above the knee: not deep enough.", thr, why
        why.append(f"Measured {v:+.2f} is inside the ±{band} band where pose-model error could flip the result.")
        return "cannot_assess", (f"Borderline: the hip ends level with the knee ({v:+.2f} thigh lengths). "
                                 f"Pose joints are joint centres, not the hip crease and top of the kneecap, so this is too close to call."), thr, why

    if cid == "B1":
        tol = a["tolerance_foot_lengths"]
        thr = {"text": f"bar within {tol} foot lengths of midfoot", "value": tol, "unit": "foot_lengths"}
        if m.get("bar_method") == "shoulder_proxy" or (b := blocked()):
            return "cannot_assess", "The bar (plate) wasn't tracked reliably, so its position over the foot can't be judged.", thr, why
        if user.get("plates_kg") is None:
            why.append(a.get("load_unknown_note", "Load unknown."))
        d = "forward of" if v > 0 else "behind" if v < 0 else "level with"
        if abs(abs(v) - tol) <= BAR_CENTRE_ERROR_FOOT:
            why.append(f"Within the plate-tracking error (about {BAR_CENTRE_ERROR_FOOT} foot lengths) of the tolerance, so the verdict could flip.")
        mx = (m.get("max_over_rep") or {}).get("value")
        extra = f" The largest offset during the rep was {mx:.2f} foot lengths." if mx is not None else ""
        if abs(v) <= tol:
            if _close(abs(v), tol):
                why.append("Close to the tolerance.")
            return "meets", f"At the bottom the bar is {abs(v):.2f} foot lengths {d} midfoot, within the tolerance.{extra}", thr, why
        if _close(abs(v), tol):
            why.append("Close to the tolerance.")
        return "does_not_meet", f"At the bottom the bar is {abs(v):.2f} foot lengths {d} midfoot, outside the tolerance.{extra}", thr, why

    if cid == "B2":
        tol, gap = a["tolerance_foot_lengths"], a["max_gap_fraction"]
        thr = {"text": f"bar drifts less than {tol} foot lengths side to side", "value": tol, "unit": "foot_lengths"}
        if v is None or m.get("provenance") == "missing" or m.get("bar_method") != "plate_hough":
            return "cannot_assess", "The bar path wasn't tracked, so its straightness can't be judged.", thr, why
        if m.get("gap_fraction", 0) > gap:
            return "cannot_assess", f"The plate was lost in {m['gap_fraction']:.0%} of the rep (limit {gap:.0%}), so the path has too many gaps.", thr, why
        if m.get("gap_fraction", 0) > 0:
            why.append(f"{m['gap_fraction']:.0%} of the path was filled in between tracked frames.")
        if v <= tol:
            return "meets", f"The bar moved {v:.2f} foot lengths side to side over the rep: close to a vertical line.", thr, why
        return "does_not_meet", f"The bar moved {v:.2f} foot lengths side to side over the rep instead of a vertical line.", thr, why

    if cid == "A1":
        band = a["band_degrees"]
        thr = {"text": f"45° ± {band}° from horizontal at the bottom", "value": [45 - band, 45 + band], "unit": "degrees"}
        bar_pos = user.get("bar_position")
        if bar_pos == "high":
            why.append("You said high-bar; the document's 45° is for low-bar, and high-bar backs are more vertical (p.14). Threshold not changed.")
        if (b := blocked()):
            return "cannot_assess", b + f" (Estimated angle {v:.0f}°.)" if v is not None else b, thr, why
        if abs(v - 45) <= band:
            return "meets", f"Back angle at the bottom is {v:.0f}° from horizontal, close to the document's 45°.", thr, why
        label = "too vertical" if v > 45 else "too horizontal (chest not up)"
        return "does_not_meet", f"Back angle at the bottom is {v:.0f}° from horizontal: {label}.", thr, why

    if cid == "K1":
        lim = a["max_forward_foot_lengths"]
        thr = {"text": f"knee between the toe and {lim} foot lengths ahead of it", "value": [0, lim], "unit": "foot_lengths"}
        if (b := blocked()):
            return "cannot_assess", b, thr, why
        if _close(v, lim) or (v < 0 and abs(v) <= 0.2 * lim):
            why.append("Close to the limit.")
        if v < 0:
            return "does_not_meet", f"At the bottom the knee is {abs(v):.2f} foot lengths behind the toe.", thr, why
        if v > lim:
            return "does_not_meet", f"At the bottom the knee is {v:.2f} foot lengths ahead of the toe: quite far forward.", thr, why
        return "meets", f"At the bottom the knee is {v:.2f} foot lengths ahead of the toe: just a little forward.", thr, why

    if cid == "F1":
        lim = a["max_heel_rise_foot_lengths"]
        thr = {"text": f"heel rises less than {lim} foot lengths", "value": lim, "unit": "foot_lengths"}
        if (b := blocked()):
            return "cannot_assess", b, thr, why
        if v <= lim:
            if _close(v, lim):
                why.append("Close to the limit.")
            return "meets", f"The heel stayed down (largest rise {max(v, 0):.2f} foot lengths).", thr, why
        if _close(v, lim):
            why.append("Close to the limit.")
        return "does_not_meet", f"The heel lifted {v:.2f} foot lengths during the rep.", thr, why

    if cid == "H1":
        lim = a["max_back_angle_open_deg"]
        thr = {"text": f"back angle opens less than {lim}° in the first third of the ascent", "value": lim, "unit": "degrees"}
        if (b := blocked()):
            return "cannot_assess", b, thr, why
        if v > lim:
            return "does_not_meet", f"The back became {v:.0f}° more upright early in the ascent: chest led instead of hips.", thr, why
        return "meets", f"The back angle changed {v:+.0f}° early in the ascent: hips led out of the bottom.", thr, why

    if cid == "T1":
        lim = a["max_dwell_s"]
        thr = {"text": f"less than {lim} s near the lowest point", "value": lim, "unit": "seconds"}
        if (b := blocked()):
            return "cannot_assess", b, thr, why
        if v <= lim:
            return "meets", f"The hips spent {v:.2f} s at the bottom: no pause.", thr, why
        return "does_not_meet", f"The hips stayed at the bottom for {v:.2f} s: a pause instead of a bounce.", thr, why

    if cid == "G1":
        lim = a["head_up_deg"]
        thr = {"text": f"flag only if the head tilts up more than {lim}°; never 'meets' from head angle", "value": lim, "unit": "degrees"}
        why.append("Head angle is not eye gaze; the video can't show where the eyes look.")
        if v is not None and prov == "observed" and v > lim:
            return "does_not_meet", f"The head is tilted up about {v:.0f}° at the bottom, which suggests looking up.", thr, why
        if v is None or prov != "observed":
            return "cannot_assess", "The face was hidden or uncertain at the bottom (often behind the plate), so head angle can't be read.", thr, why
        return "cannot_assess", f"The head isn't tilted up (about {v:.0f}°), but gaze itself can't be confirmed from video.", thr, why

    if cid == "P1":
        thr = {"text": "indicator only; the scapula can't be seen", "value": None, "unit": None}
        if v is None:
            return "cannot_assess", "Bar placement can't be judged: the scapula isn't visible and the bar wasn't tracked.", thr, why
        hint = "at or above the shoulder point (likely high-bar)" if v < -0.15 else "near or below the shoulder point (consistent with low-bar)"
        return "cannot_assess", f"Indicator only: the bar centre sits {hint}. The scapula itself isn't visible, so the standard can't be judged.", thr, why

    raise KeyError(f"No rule shape for criterion {cid}; add one or use the Claude assessor.")


def _uncertainty(result: str, why: list[str], prov: str | None) -> dict:
    if result == "cannot_assess":
        level = "high"
    elif any(("Close to" in w) or ("could flip" in w) for w in why) or prov == "estimated":
        level = "medium"
    else:
        level = "low"
    return {"level": level, "reasons": why}


def _gate(rep: dict, skill: dict) -> str | None:
    """Rep-level gate: not filmed side-on -> every criterion cannot_assess."""
    lim = skill["video_requirements"].get("side_on_max_gap_torso_lengths")
    q = rep.get("quality", {})
    gaps = [g for g in (q.get("side_on_hip_gap_torso"), q.get("side_on_shoulder_gap_torso")) if g is not None]
    if lim is not None and gaps and min(gaps) > lim:
        return (f"The camera isn't side-on for this rep: left and right hips are {min(gaps):.2f} torso lengths apart "
                f"(limit {lim}). Measurements from an angled view are distorted.")
    vr = skill["video_requirements"]
    tilt, max_tilt = q.get("camera_tilt_deg"), vr.get("max_camera_tilt_deg")
    if tilt is not None and max_tilt is not None and abs(tilt) > max_tilt:
        # Heel->toe stands in for the floor line, so this also fires when the foot points are misplaced
        # (small or blurry feet): seen on a level 640x480 video where the knee/toe reading was also wrong.
        return (f"The foot looks tilted {abs(tilt):.0f}° when standing (limit {max_tilt}°): either the camera isn't level "
                f"or the foot points couldn't be placed reliably. Either way heights and positions would be skewed, "
                f"so nothing can be judged. Hold the phone level and film closer or in higher resolution.")
    px, min_px = q.get("thigh_length_px"), vr.get("min_thigh_length_px")
    if px is not None and min_px is not None and px < min_px:
        return (f"The lifter is too small in the frame: the thigh is only {px:.0f} px long (needs {min_px}). "
                f"Film closer or at a higher resolution.")
    return None


def _progression(reps: list[dict], skill: dict) -> dict:
    pg = skill["progression_guidance"]
    rules = {r["id"]: r for r in pg["rules"]}
    by = lambda cid: [f["result"] for r in reps for f in r["findings"] if f["criterion"] == cid]
    d1, b1 = by("D1"), by("B1")
    if not reps:
        return {"advice": "no_advice", "text": "No assessable reps, so the app can't advise on adding weight.", "rules": []}
    if "does_not_meet" in d1:
        return {"advice": "hold", "text": f"The coaching document's rule: \"{rules['PG1']['source_quote_short']}\" (p.{rules['PG1']['pages'][0]}). Depth fell short, so don't add weight yet.", "rules": ["PG1"]}
    if "does_not_meet" in b1:
        return {"advice": "hold", "text": "The bar drifted off midfoot at this load. The document asks for more precision as weight goes up (p.11), so hold this weight until balance is fixed.", "rules": ["PG2"]}
    if all(x == "cannot_assess" for x in d1) or all(x == "cannot_assess" for x in b1):
        return {"advice": "no_advice", "text": "Depth or bar balance couldn't be judged from this video, so the app can't advise on adding weight. A clearer side view would help.", "rules": []}
    fails = [sum(f["result"] == "does_not_meet" for f in r["findings"]) for r in reps]
    if len(fails) > 1 and fails[-1] > fails[0]:
        return {"advice": "hold", "text": "Form on the last rep was worse than on the first. The document uses sets of five so fatigue shows (p.33): hold this weight.", "rules": ["PG5"]}
    if any(f["result"] == "does_not_meet" for r in reps for f in r["findings"]):
        return {"advice": "hold", "text": "Some criteria didn't meet the standard. The document's rule is to add weight only until the next jump would change your form (p.33).", "rules": ["PG2"]}
    return {"advice": "may_add", "text": f"Every criterion the app could judge met the standard. The document's rule: {rules['PG2']['rule']} {rules['PG3']['rule']} ({rules['PG3']['caveat']}) You decide.", "rules": ["PG2", "PG3"]}


def assess(measurements: dict, skill: dict, user_inputs: dict | None = None) -> dict:
    user = {"plates_kg": None, "bar_position": None, **(user_inputs or {})}
    crit = _crit(skill)
    out_reps = []
    for rep in measurements.get("reps", []):
        gate = _gate(rep, skill)
        findings = []
        for cid, c in crit.items():
            m = rep["measurements"].get(cid, {"value": None, "provenance": "missing"})
            result, expl, thr, why = _judge(cid, c, m, user)
            if gate:
                result, expl = "cannot_assess", gate
            thr["origin"] = c["assumptions"].get("origin")
            findings.append({
                "rep": rep["rep"], "criterion": cid, "name": c["name"],
                "source_pages": c["source_pages"], "source_quote_short": c.get("source_quote_short"),
                "result": result,
                "frame": m.get("frame", rep["bottom_frame"]), "time_s": m.get("time_s", rep["bottom_s"]),
                "measurement": {k: m.get(k) for k in m if k not in ("frame", "time_s")},
                "threshold": thr,
                "explanation": expl,
                "feedback": {"cue": c["cue"], "cue_pages": c["cue_pages"]} if result == "does_not_meet" else None,
                "uncertainty": _uncertainty(result, why, m.get("provenance")),
            })
        out_reps.append({k: rep[k] for k in ("rep", "start_s", "bottom_s", "end_s", "start_frame", "bottom_frame", "end_frame", "complete")}
                        | {"gate": gate, "findings": findings})

    counts = {r: sum(f["result"] == r for rp in out_reps for f in rp["findings"]) for r in RESULTS}
    if out_reps:
        headline = f"{len(out_reps)} rep{'s' if len(out_reps) != 1 else ''} analysed: {counts['meets']} meet, {counts['does_not_meet']} don't meet, {counts['cannot_assess']} can't be judged from this video."
    else:
        rej = measurements.get("rejected_rep_candidates", [])
        reasons = sorted({r["reason"] for r in rej})
        headline = "No assessable reps found." + (f" {len(rej)} possible rep(s) were set aside: {', '.join(reasons)}." if rej else "")
    return {
        "assessor": "rules",
        "generated_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "skill_version": skill["version"], "skill_sha256": skill["_sha256"],
        "measured_with_skill": measurements.get("skill_version"),
        "user_inputs": user,
        "summary": {"headline": headline, "counts": counts, "reps": len(out_reps)},
        "reps": out_reps,
        "rejected_rep_candidates": measurements.get("rejected_rep_candidates", []),
        "progression": _progression(out_reps, skill),
        "not_assessable_side_view": skill["not_assessable_side_view"],
    }
