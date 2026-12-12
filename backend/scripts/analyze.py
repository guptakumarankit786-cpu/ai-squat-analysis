"""CLI: run the pipeline on a video and render evidence images for checking by eye.

Usage: python -m backend.scripts.analyze <video> <out_dir>
Writes the job outputs plus out_dir/debug/rep<N>_bottom.jpg and out_dir/debug/contact_sheet.jpg.
"""
from __future__ import annotations

import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

from backend.app.pipeline.run import analyse
from backend.app.skill import load_skill

COL = {"observed": (60, 220, 60), "tracked": (60, 220, 60), "estimated": (0, 200, 255), "proxy": (0, 140, 255), "missing": (0, 0, 255)}
BONES = [("ear", "shoulder"), ("shoulder", "hip"), ("hip", "knee"), ("knee", "ankle"), ("ankle", "heel"), ("heel", "toe"), ("ankle", "toe")]


def draw(frame, fr, f, upto=None):
    P = fr["points"]
    def pt(k):
        x, y = P[k]["x"][f], P[k]["y"][f]
        return None if x is None or y is None else (int(x), int(y))
    for a, b in BONES:
        pa, pb = pt(a), pt(b)
        if pa and pb:
            est = "observed" not in (P[a]["status"][f], P[b]["status"][f]) or P[a]["status"][f] != P[b]["status"][f]
            cv2.line(frame, pa, pb, COL["estimated"] if est else COL["observed"], 3)
    for k in P:
        p = pt(k)
        if p:
            st = P[k]["status"][f]
            cv2.circle(frame, p, 7, COL[st], -1 if st == "observed" else 2)
    B = fr["bar"]
    path = [(int(B["x"][i]), int(B["y"][i])) for i in range(0, (upto or f) + 1) if B["x"][i] is not None]
    for a, b in zip(path, path[1:]):
        cv2.line(frame, a, b, (255, 0, 255), 2)
    if B["x"][f] is not None:
        cv2.circle(frame, (int(B["x"][f]), int(B["y"][f])), 10, COL.get(B["status"][f], (255, 255, 255)), 3)
    # midfoot vertical line
    hx, tx = P["heel"]["x"][f], P["toe"]["x"][f]
    if hx is not None and tx is not None:
        mx = int((hx + tx) / 2)
        cv2.line(frame, (mx, 0), (mx, frame.shape[0]), (255, 255, 0), 1)
    return frame


def main(video: str, out: str) -> None:
    out_dir = Path(out)
    skill = load_skill()
    t0 = time.time()
    m = analyse(Path(video), out_dir, skill, progress=lambda s, p: print(f"  [{p:4.0%}] {s}", flush=True))
    print(f"done in {time.time() - t0:.1f}s")
    fr = json.loads((out_dir / "frames.json").read_text())
    dbg = out_dir / "debug"
    dbg.mkdir(exist_ok=True)
    cap = cv2.VideoCapture(str(out_dir / "video.mp4"))
    tiles = []
    for rep in m["reps"]:
        for label, f in (("start", rep["start_frame"]), ("bottom", rep["bottom_frame"]), ("end", rep["end_frame"])):
            cap.set(cv2.CAP_PROP_POS_FRAMES, f)
            ok, frame = cap.read()
            if not ok:
                continue
            frame = draw(frame, fr, f, upto=rep["end_frame"] if label == "end" else f)
            y = 40
            lines = [f"rep {rep['rep']} {label}  t={f / fr['fps']:.2f}s  f={f}"]
            if label == "bottom":
                for cid, mm in rep["measurements"].items():
                    v = mm["value"]
                    lines.append(f"{cid} {mm['name']}={v if v is not None else 'n/a'} [{mm['provenance']}]")
            for line in lines:
                cv2.putText(frame, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (0, 0, 0), 5)
                cv2.putText(frame, line, (12, y), cv2.FONT_HERSHEY_SIMPLEX, 0.75, (255, 255, 255), 2)
                y += 30
            if label == "bottom":
                cv2.imwrite(str(dbg / f"rep{rep['rep']}_bottom.jpg"), frame)
            tiles.append(cv2.resize(frame, (frame.shape[1] * 640 // frame.shape[0], 640)))
    if tiles:
        cv2.imwrite(str(dbg / "contact_sheet.jpg"), np.hstack(tiles))
    print(json.dumps({k: m[k] for k in ("video", "pose", "facing", "scales_px", "bar")}, indent=1))
    for rep in m["reps"]:
        print(f"rep {rep['rep']}: {rep['start_s']}-{rep['bottom_s']}-{rep['end_s']}s complete={rep['complete']} quality={rep['quality']}")
        for cid, mm in rep["measurements"].items():
            print(f"   {cid}: {mm['name']} = {mm['value']} {mm['unit']} [{mm['provenance']}]")


if __name__ == "__main__":
    main(sys.argv[1], sys.argv[2])
