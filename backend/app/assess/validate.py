"""Guard every report (from the rules engine or an AI assessor) against the skill and the measurements.

A report that fails validation is not shown as-is: the job falls back to the rules engine, or the
offending finding is downgraded to cannot_assess. The checks are the ones a reviewer would ask:
is every citation real, every number traceable, every verdict backed by a measurement?
"""
from __future__ import annotations

from .rules import RESULTS


def validate(report: dict, measurements: dict, skill: dict) -> list[str]:
    errors: list[str] = []
    crit = {c["id"]: c for c in skill["criteria"]}
    reps_in = {r["rep"]: r for r in measurements.get("reps", [])}

    if {r["rep"] for r in report.get("reps", [])} != set(reps_in):
        errors.append("Report reps don't match the measured reps.")

    for rep in report.get("reps", []):
        seen = set()
        for f in rep.get("findings", []):
            cid, where = f.get("criterion"), f"rep {rep.get('rep')} {f.get('criterion')}"
            seen.add(cid)
            if cid not in crit:
                errors.append(f"{where}: criterion not in the skill."); continue
            c = crit[cid]
            if f.get("result") not in RESULTS:
                errors.append(f"{where}: invalid result {f.get('result')!r}.")
            if not f.get("source_pages") or not set(f["source_pages"]) <= set(c["source_pages"]):
                errors.append(f"{where}: cites pages {f.get('source_pages')} not listed for this criterion {c['source_pages']}.")
            if any(not isinstance(p, int) or p < 1 or p > 35 for p in (f.get("source_pages") or [])):
                errors.append(f"{where}: page outside the 35-page reference.")
            m = f.get("measurement") or {}
            measured = reps_in.get(rep.get("rep"), {}).get("measurements", {}).get(cid, {})
            if m.get("value") != measured.get("value"):
                errors.append(f"{where}: measurement value {m.get('value')} differs from the pipeline's {measured.get('value')}.")
            if f.get("result") in ("meets", "does_not_meet"):
                if m.get("value") is None:
                    errors.append(f"{where}: verdict without a measured value.")
                if c.get("side_view_assessable") == "low_confidence" and f["result"] == "meets":
                    errors.append(f"{where}: low-confidence criterion may not return 'meets'.")
            if cid == "P1" and f.get("result") != "cannot_assess":
                errors.append(f"{where}: P1 must be cannot_assess (scapula not visible).")
            if f.get("result") == "does_not_meet" and not (f.get("feedback") or {}).get("cue"):
                errors.append(f"{where}: failing finding without document feedback.")
            if not f.get("explanation"):
                errors.append(f"{where}: missing explanation.")
            if not (f.get("uncertainty") or {}).get("level"):
                errors.append(f"{where}: missing uncertainty.")
        missing = set(crit) - seen
        if missing:
            errors.append(f"rep {rep.get('rep')}: no finding for {sorted(missing)}.")
    return errors
