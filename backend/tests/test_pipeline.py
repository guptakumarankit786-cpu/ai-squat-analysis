"""Unit tests for the pure parts of the measurement pipeline (no video or model needed)."""
import numpy as np

from backend.app.pipeline.measure import _prov, facing_sign, measure_rep
from backend.app.pipeline.reps import find_reps
from backend.app.skill import load_skill

FPS = 30.0


def _hip_curve(n=300, bottoms=(75, 225), depth=200.0, half_width=30):
    """Standing at y=500, smooth dips of `depth` px at each bottom frame."""
    y = np.full(n, 500.0)
    for b in bottoms:
        for f in range(b - half_width, b + half_width + 1):
            y[f] = 500 + depth * np.cos((f - b) / half_width * np.pi / 2) ** 2
    return y


def test_prov_takes_worst_input():
    assert _prov("observed", "tracked") == "observed"
    assert _prov("observed", "estimated") == "estimated"
    assert _prov("proxy", "observed") == "estimated"
    assert _prov("observed", "missing") == "missing"


def test_find_reps_counts_two_clean_reps():
    reps = find_reps(_hip_curve(), femur_px=160, fps=FPS)
    assert [r["bottom_frame"] for r in reps] == [75, 225]
    assert all(r["complete"] for r in reps)


def test_find_reps_rejects_short_noise_dip():
    y = _hip_curve(bottoms=(75, 225))
    y[150:157] += np.array([0, 40, 80, 120, 80, 40, 0])  # 0.2 s blip, 0.75 femur deep
    reps = find_reps(y, femur_px=160, fps=FPS)
    assert [r["bottom_frame"] for r in reps] == [75, 225]
    assert any(r["reason"] == "too short" for r in find_reps.rejected)


def test_find_reps_rejects_low_confidence_rep():
    usable = np.ones(300, bool)
    usable[190:260] = False  # second rep mostly unusable
    reps = find_reps(_hip_curve(), femur_px=160, fps=FPS, usable=usable)
    assert [r["bottom_frame"] for r in reps] == [75]
    assert find_reps.rejected[0]["reason"] == "too little usable hip/knee data"


def _track(x, y, status="observed"):
    n = len(x)
    return {"x": np.asarray(x, float), "y": np.asarray(y, float), "vis": np.ones(n), "status": np.array([status] * n, dtype=object)}


def test_facing_sign_unknown_when_feet_missing():
    tr = {"toe": _track([np.nan] * 5, [0] * 5), "heel": _track([np.nan] * 5, [0] * 5)}
    assert facing_sign(tr) == 0
    tr = {"toe": _track([90] * 5, [0] * 5), "heel": _track([100] * 5, [0] * 5)}
    assert facing_sign(tr) == -1


def _synthetic_scene(n=60):
    const = lambda v: [v] * n
    hip_y = 500 + 200 * np.sin(np.linspace(0, np.pi, n))  # one rep, bottom at n/2
    tr = {
        "hip": _track(const(300), hip_y), "knee": _track(const(200), const(650)),
        "shoulder": _track(const(250), hip_y - 200), "ankle": _track(const(210), const(900)),
        "heel": _track(const(250), const(950)), "toe": _track(const(150), const(950)),
        "ear": _track(const(240), hip_y - 260), "nose": _track(const(220), hip_y - 255),
    }
    bar = {"x": np.full(n, 190.0), "y": hip_y - 210, "status": np.array(["tracked"] * n), "method": "plate_hough"}
    rep = {"start_frame": 0, "bottom_frame": n // 2, "end_frame": n - 1}
    scales = {"femur_px": 160.0, "foot_px": 100.0, "torso_px": 220.0}
    return tr, bar, rep, scales


def test_b1_max_over_rep_ignores_frames_with_missing_midfoot():
    tr, bar, rep, scales = _synthetic_scene()
    bar["x"][5] = 600.0               # a huge offset...
    tr["toe"]["x"][5] = np.nan        # ...in a frame where midfoot is unknown
    tr["toe"]["status"][5] = "missing"
    m = measure_rep(rep, tr, bar, scales, facing=-1, fps=FPS, skill=load_skill())
    mx = m["B1"]["max_over_rep"]
    assert mx["frame"] != 5
    assert abs(mx["value"] - 0.1) < 1e-6  # bar 10 px from midfoot (x=200) / 100 px foot
    assert mx["provenance"] == "observed"


def test_direction_values_missing_when_facing_unknown():
    tr, bar, rep, scales = _synthetic_scene()
    m = measure_rep(rep, tr, bar, scales, facing=0, fps=FPS, skill=load_skill())
    for cid in ("B1", "K1", "G1"):
        assert m[cid]["value"] is None and m[cid]["provenance"] == "missing", cid
    assert m["D1"]["value"] is not None  # depth doesn't depend on direction


def test_estimated_input_makes_measurement_estimated():
    tr, bar, rep, scales = _synthetic_scene()
    tr["shoulder"]["status"][:] = "estimated"  # e.g. hidden behind the plate
    m = measure_rep(rep, tr, bar, scales, facing=-1, fps=FPS, skill=load_skill())
    assert m["A1"]["provenance"] == "estimated"
    assert m["D1"]["provenance"] == "observed"


def test_f1_real_heel_lift_counts_but_foot_tilt_artefact_does_not():
    skill = load_skill()
    # Artefact (seen on the sample and its mirror): heel point rises 20 px, ankle doesn't move.
    tr, bar, rep, scales = _synthetic_scene()
    tr["heel"]["y"][25:35] -= 20
    m = measure_rep(rep, tr, bar, scales, facing=-1, fps=FPS, skill=skill)
    assert m["F1"]["value"] == 0.0 and m["F1"]["raw_heel_rise"] == 0.2
    # Real lift: the foot pivots on its ball, so the ankle rises with the heel.
    tr, bar, rep, scales = _synthetic_scene()
    tr["heel"]["y"][25:35] -= 15
    tr["ankle"]["y"][25:35] -= 12
    m = measure_rep(rep, tr, bar, scales, facing=-1, fps=FPS, skill=skill)
    assert abs(m["F1"]["value"] - 0.12) < 1e-6  # counted as far as the ankle confirms
