"""Run a set of videos through the full pipeline + rule engine and print a comparison table.

python -m backend.scripts.evidence <out_dir> <video> [<video> ...]
Writes <out_dir>/<name>/ (video, frames, measurements, report) and <out_dir>/summary.json.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

from backend.app.assess.rules import assess
from backend.app.assess.validate import validate
from backend.app.pipeline.run import analyse
from backend.app.pipeline.video import PipelineError
from backend.app.skill import load_skill


def main(out: Path, videos: list[Path]) -> None:
    skill = load_skill()
    rows = []
    for v in videos:
        d = out / v.stem
        t0 = time.time()
        try:
            m = analyse(v, d, skill)
            r = assess(m, skill, {})
            errs = validate(r, m, skill)
            (d / "report.json").write_text(json.dumps(r, indent=2), encoding="utf-8")
            rows.append({
                "video": v.name, "seconds": round(time.time() - t0, 1), "reps": len(r["reps"]),
                "facing": m["facing"], "bar_detect": m["bar"]["detection_fraction"], "bar_method": m["bar"]["method"],
                "headline": r["summary"]["headline"], "valid": not errs,
                "results": {f"r{rp['rep']}": {f["criterion"]: f["result"] for f in rp["findings"]} for rp in r["reps"]},
                "values": {f"r{rp['rep']}": {f["criterion"]: f["measurement"].get("value") for f in rp["findings"]} for rp in r["reps"]},
                "rejected": [c["reason"] for c in m.get("rejected_rep_candidates", [])],
            })
        except PipelineError as e:
            rows.append({"video": v.name, "seconds": round(time.time() - t0, 1), "error": str(e)})
        print(json.dumps(rows[-1])[:400], flush=True)
    (out / "summary.json").write_text(json.dumps(rows, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main(Path(sys.argv[1]), [Path(p) for p in sys.argv[2:]])
