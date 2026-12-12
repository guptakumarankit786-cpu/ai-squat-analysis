"""Tests for the rules assessor and the report validator.

The skill is the real criteria.json (loaded via load_skill); measurements are small synthetic dicts
shaped like the pipeline's measurements.json, so no video, model or git-ignored data is needed.
"""
import copy

import pytest

from backend.app.assess.rules import assess
from backend.app.assess.validate import validate
from backend.app.skill import load_skill

ALL_CRITERIA = ["D1", "B1", "B2", "A1", "K1", "F1", "H1", "T1", "G1", "P1"]


@pytest.fixture(scope="module")
def _skill_master():
    return load_skill()


@pytest.fixture
def skill(_skill_master):
    # Fresh copy per test so a mutation in one test can never leak into another.
    return copy.deepcopy(_skill_master)


def _obs(value, **extra):
    return {"value": value, "provenance": "observed", "frame": 65, "time_s": 2.167, **extra}


def good_measurements():
    """One rep where every judgeable criterion clearly meets the standard."""
    return {
        "D1": _obs(0.30, unit="femur_lengths", inputs={"hip": "observed", "knee": "observed"}),
        "B1": _obs(0.01, unit="foot_lengths", inputs={"bar": "tracked", "midfoot": "observed"},
                   max_over_rep={"value": 0.05, "frame": 70, "time_s": 2.3, "provenance": "observed"}),
        "B2": _obs(0.10, unit="foot_lengths", gap_fraction=0.0, bar_method="plate_hough"),
        "A1": _obs(45.0, unit="degrees_from_horizontal", inputs={"shoulder": "observed", "hip": "observed"}),
        "K1": _obs(0.15, unit="foot_lengths", inputs={"knee": "observed", "toe": "observed"}),
        "F1": _obs(0.0, unit="foot_lengths"),
        "H1": _obs(0.0, unit="degrees"),
        "T1": _obs(0.10, unit="seconds"),
        "G1": _obs(-20.0, unit="degrees", inputs={"ear": "observed", "nose": "observed"}),
        "P1": {**_obs(0.10, unit="torso_lengths"), "provenance": "estimated"},
    }


def make_rep(n=1, measurements=None, hip_gap=0.05, shoulder_gap=0.05):
    return {
        "rep": n, "start_frame": 16, "bottom_frame": 65, "end_frame": 103,
        "start_s": 0.533, "bottom_s": 2.167, "end_s": 3.433, "complete": True,
        "quality": {"side_on_hip_gap_torso": hip_gap, "side_on_shoulder_gap_torso": shoulder_gap},
        "measurements": measurements if measurements is not None else good_measurements(),
    }


def make_meas(*reps, rejected=None):
    return {"skill_version": "test", "reps": list(reps), "rejected_rep_candidates": rejected or []}


def run_one(skill, cid, m, user=None):
    """Assess a single criterion measurement inside an otherwise-good rep; return that finding."""
    ms = good_measurements()
    ms[cid] = m
    report = assess(make_meas(make_rep(measurements=ms)), skill, user)
    return next(f for f in report["reps"][0]["findings"] if f["criterion"] == cid)


def crit(skill, cid):
    return next(c for c in skill["criteria"] if c["id"] == cid)


# 1. Rule changes in the skill change the verdict with no code change ---------------------------

def test_d1_verdict_flips_when_skill_band_is_narrowed(skill):
    assert run_one(skill, "D1", _obs(0.01))["result"] == "cannot_assess"
    crit(skill, "D1")["assumptions"]["uncertainty_band_femur_lengths"] = 0.005
    f = run_one(skill, "D1", _obs(0.01))
    assert f["result"] == "meets"
    assert f["threshold"]["value"] == 0.005


def test_b1_verdict_flips_when_skill_tolerance_is_widened(skill):
    assert run_one(skill, "B1", _obs(0.30))["result"] == "does_not_meet"
    crit(skill, "B1")["assumptions"]["tolerance_foot_lengths"] = 0.35
    assert run_one(skill, "B1", _obs(0.30))["result"] == "meets"


def test_cue_and_pages_are_read_from_skill(skill):
    c = crit(skill, "D1")
    c["cue"], c["source_pages"] = "Edited cue.", [2]
    f = run_one(skill, "D1", _obs(-0.5))
    assert f["feedback"]["cue"] == "Edited cue."
    assert f["source_pages"] == [2]


# 2. Decision shape per criterion at boundaries --------------------------------------------------

@pytest.mark.parametrize("value,expected", [
    (0.16, "meets"), (0.15, "cannot_assess"), (0.0, "cannot_assess"),
    (-0.15, "cannot_assess"), (-0.16, "does_not_meet"),
])
def test_d1_band_boundaries(skill, value, expected):
    assert run_one(skill, "D1", _obs(value))["result"] == expected


@pytest.mark.parametrize("value,expected,direction", [
    (0.25, "meets", "forward of"), (0.26, "does_not_meet", "forward of"),
    (-0.25, "meets", "behind"), (-0.26, "does_not_meet", "behind"),
])
def test_b1_tolerance_and_direction_text(skill, value, expected, direction):
    f = run_one(skill, "B1", _obs(value))
    assert f["result"] == expected
    assert f"{direction} midfoot" in f["explanation"]


# Regression: bug found by the test agent, fixed (was "0.00 ... behind midfoot").
def test_b1_zero_offset_is_not_described_as_behind(skill):
    f = run_one(skill, "B1", _obs(0.0))
    assert f["result"] == "meets"
    assert "behind" not in f["explanation"]


def test_b1_shoulder_proxy_bar_cannot_assess(skill):
    assert run_one(skill, "B1", _obs(0.0, bar_method="shoulder_proxy"))["result"] == "cannot_assess"


def test_b1_unknown_load_is_noted_in_uncertainty(skill):
    f = run_one(skill, "B1", _obs(0.01))
    assert any("load" in r.lower() for r in f["uncertainty"]["reasons"])
    f2 = run_one(skill, "B1", _obs(0.01), user={"plates_kg": 40})
    assert not any("load" in r.lower() for r in f2["uncertainty"]["reasons"])


@pytest.mark.parametrize("gap,expected", [(0.21, "cannot_assess"), (0.20, "meets"), (0.0, "meets")])
def test_b2_gap_fraction_limit(skill, gap, expected):
    assert run_one(skill, "B2", _obs(0.10, gap_fraction=gap, bar_method="plate_hough"))["result"] == expected


def test_b2_tolerance_and_untracked_bar(skill):
    assert run_one(skill, "B2", _obs(0.26, gap_fraction=0.0, bar_method="plate_hough"))["result"] == "does_not_meet"
    assert run_one(skill, "B2", _obs(0.10, gap_fraction=0.0, bar_method="shoulder_proxy"))["result"] == "cannot_assess"


@pytest.mark.parametrize("angle,expected,label", [
    (35.0, "meets", None), (55.0, "meets", None),
    (56.0, "does_not_meet", "too vertical"), (34.0, "does_not_meet", "too horizontal"),
])
def test_a1_band_and_direction_label(skill, angle, expected, label):
    f = run_one(skill, "A1", _obs(angle))
    assert f["result"] == expected
    if label:
        assert label in f["explanation"]


def test_a1_high_bar_adds_context_but_keeps_threshold(skill):
    f = run_one(skill, "A1", _obs(60.0), user={"bar_position": "high"})
    assert f["result"] == "does_not_meet"
    assert f["threshold"]["value"] == [35, 55]
    assert any("high-bar" in r for r in f["uncertainty"]["reasons"])


@pytest.mark.parametrize("value,expected,text", [
    (-0.01, "does_not_meet", "behind the toe"), (0.0, "meets", None),
    (0.30, "meets", None), (0.31, "does_not_meet", "quite far forward"),
])
def test_k1_shape(skill, value, expected, text):
    f = run_one(skill, "K1", _obs(value))
    assert f["result"] == expected
    if text:
        assert text in f["explanation"]


@pytest.mark.parametrize("cid,limit", [("F1", 0.08), ("H1", 10), ("T1", 0.3)])
def test_upper_limit_criteria_boundaries(skill, cid, limit):
    assert run_one(skill, cid, _obs(limit))["result"] == "meets"
    assert run_one(skill, cid, _obs(limit + 0.01))["result"] == "does_not_meet"


@pytest.mark.parametrize("value,prov,expected", [
    (16.0, "observed", "does_not_meet"), (15.0, "observed", "cannot_assess"),
    (-30.0, "observed", "cannot_assess"), (40.0, "estimated", "cannot_assess"),
    (None, "missing", "cannot_assess"),
])
def test_g1_never_meets(skill, value, prov, expected):
    assert run_one(skill, "G1", {"value": value, "provenance": prov})["result"] == expected


@pytest.mark.parametrize("value,prov", [(-0.5, "observed"), (0.2, "observed"), (0.1, "estimated"), (None, "missing")])
def test_p1_always_cannot_assess(skill, value, prov):
    f = run_one(skill, "P1", {"value": value, "provenance": prov})
    assert f["result"] == "cannot_assess"
    assert f["feedback"] is None


# 3. Provenance --------------------------------------------------------------------------------

GATED_BY_PROVENANCE = ["D1", "B1", "A1", "K1", "F1", "H1", "T1", "G1"]


@pytest.mark.parametrize("cid", GATED_BY_PROVENANCE)
def test_estimated_input_blocks_verdict(skill, cid):
    # A value that would otherwise fail, so a verdict would be visible if provenance were ignored.
    bad = {"D1": -0.5, "B1": 0.9, "A1": 80.0, "K1": -0.5, "F1": 0.5, "H1": 40.0, "T1": 2.0, "G1": 40.0}[cid]
    f = run_one(skill, cid, {"value": bad, "provenance": "estimated", "inputs": {"hip": "estimated"}})
    assert f["result"] == "cannot_assess"
    assert f["feedback"] is None


@pytest.mark.parametrize("cid", ALL_CRITERIA)
def test_missing_value_never_yields_verdict(skill, cid):
    m = {"value": None, "provenance": "missing", "bar_method": "plate_hough", "gap_fraction": 0.0}
    assert run_one(skill, cid, m)["result"] == "cannot_assess"


@pytest.mark.parametrize("cid", ALL_CRITERIA)
def test_absent_measurement_is_cannot_assess(skill, cid):
    ms = good_measurements()
    del ms[cid]
    report = assess(make_meas(make_rep(measurements=ms)), skill)
    f = next(f for f in report["reps"][0]["findings"] if f["criterion"] == cid)
    assert f["result"] == "cannot_assess"


def test_estimated_input_named_in_explanation(skill):
    f = run_one(skill, "D1", {"value": 0.5, "provenance": "estimated", "inputs": {"hip": "estimated", "knee": "observed"}})
    assert "(hip)" in f["explanation"]


# Regression: bug found by the test agent, fixed (B2 now blocks on missing provenance).
def test_b2_missing_provenance_blocks_verdict(skill):
    f = run_one(skill, "B2", {"value": 0.9, "provenance": "missing", "bar_method": "plate_hough", "gap_fraction": 0.0})
    assert f["result"] == "cannot_assess"


# 4. Side-on gate -------------------------------------------------------------------------------

def test_angled_view_makes_every_finding_cannot_assess(skill):
    bad = good_measurements()
    bad["D1"] = _obs(-0.5)  # would be does_not_meet
    report = assess(make_meas(make_rep(measurements=bad, hip_gap=0.16, shoulder_gap=0.20)), skill)
    rep = report["reps"][0]
    assert rep["gate"] and "side-on" in rep["gate"]
    assert {f["result"] for f in rep["findings"]} == {"cannot_assess"}
    assert all(f["feedback"] is None for f in rep["findings"])


def test_gate_limit_comes_from_skill_and_is_strict(skill):
    rep = make_rep(hip_gap=0.15, shoulder_gap=0.15)
    assert assess(make_meas(rep), skill)["reps"][0]["gate"] is None
    skill["video_requirements"]["side_on_max_gap_torso_lengths"] = 0.10
    assert assess(make_meas(rep), skill)["reps"][0]["gate"] is not None


def test_gate_not_applied_without_quality_data(skill):
    rep = make_rep()
    rep["quality"] = {}
    assert assess(make_meas(rep), skill)["reps"][0]["gate"] is None


# 5. Zero reps -----------------------------------------------------------------------------------

def test_zero_reps_headline_lists_rejected_candidates(skill):
    rej = [{"reason": "too short", "bottom_frame": 40}, {"reason": "too shallow", "bottom_frame": 90}]
    report = assess(make_meas(rejected=rej), skill)
    h = report["summary"]["headline"]
    assert "No assessable reps" in h and "2 possible rep(s)" in h
    assert "too short" in h and "too shallow" in h
    assert report["progression"]["advice"] == "no_advice"
    assert report["summary"]["reps"] == 0


def test_zero_reps_without_candidates(skill):
    report = assess(make_meas(), skill)
    assert report["summary"]["headline"] == "No assessable reps found."
    assert report["progression"]["advice"] == "no_advice"


# 6. Progression ---------------------------------------------------------------------------------

def test_depth_failure_holds_weight_citing_pg1(skill):
    ms = good_measurements()
    ms["D1"] = _obs(-0.5)
    prog = assess(make_meas(make_rep(measurements=ms)), skill)["progression"]
    assert prog["advice"] == "hold"
    assert prog["rules"] == ["PG1"]
    assert "p.19" in prog["text"]


def test_all_meets_allows_adding_weight(skill):
    report = assess(make_meas(make_rep(1), make_rep(2)), skill)
    assert report["summary"]["counts"]["does_not_meet"] == 0
    assert report["progression"]["advice"] == "may_add"
    assert report["progression"]["rules"] == ["PG2", "PG3"]


def test_bar_failure_holds_citing_pg2(skill):
    ms = good_measurements()
    ms["B1"] = _obs(0.9)
    prog = assess(make_meas(make_rep(measurements=ms)), skill)["progression"]
    assert (prog["advice"], prog["rules"]) == ("hold", ["PG2"])


def test_depth_unjudgeable_gives_no_advice(skill):
    ms = good_measurements()
    ms["D1"] = _obs(0.0)
    assert assess(make_meas(make_rep(measurements=ms)), skill)["progression"]["advice"] == "no_advice"


def test_last_rep_worse_than_first_holds_citing_pg5(skill):
    worse = good_measurements()
    worse["T1"] = _obs(1.0)
    prog = assess(make_meas(make_rep(1), make_rep(2, measurements=worse)), skill)["progression"]
    assert (prog["advice"], prog["rules"]) == ("hold", ["PG5"])


# 7. Validator -----------------------------------------------------------------------------------

@pytest.fixture
def clean(skill):
    meas = make_meas(make_rep(1), make_rep(2))
    return assess(meas, skill), meas


def _finding(report, cid, rep=0):
    return next(f for f in report["reps"][rep]["findings"] if f["criterion"] == cid)


def test_clean_report_passes(skill, clean):
    report, meas = clean
    assert validate(report, meas, skill) == []


def test_report_with_failures_and_gate_still_passes(skill):
    ms = good_measurements()
    ms["D1"], ms["A1"] = _obs(-0.5), _obs(80.0)
    meas = make_meas(make_rep(1, measurements=ms), make_rep(2, hip_gap=0.5, shoulder_gap=0.5))
    assert validate(assess(meas, skill), meas, skill) == []


def test_validator_rejects_page_outside_criterion(skill, clean):
    report, meas = clean
    _finding(report, "D1")["source_pages"] = [2, 9]
    errs = validate(report, meas, skill)
    assert len(errs) == 1 and "rep 1 D1" in errs[0] and "cites pages" in errs[0]


def test_validator_rejects_changed_value(skill, clean):
    report, meas = clean
    _finding(report, "B1")["measurement"]["value"] = 0.99
    errs = validate(report, meas, skill)
    assert len(errs) == 1 and "differs" in errs[0]


def test_validator_rejects_p1_verdict(skill, clean):
    report, meas = clean
    _finding(report, "P1")["result"] = "meets"
    errs = validate(report, meas, skill)
    assert any("P1 must be cannot_assess" in e for e in errs)


def test_validator_rejects_missing_finding(skill, clean):
    report, meas = clean
    report["reps"][1]["findings"] = [f for f in report["reps"][1]["findings"] if f["criterion"] != "K1"]
    assert validate(report, meas, skill) == ["rep 2: no finding for ['K1']."]


def test_validator_rejects_failure_without_cue(skill, clean):
    report, meas = clean
    f = _finding(report, "T1")
    f["result"], f["feedback"] = "does_not_meet", None
    errs = validate(report, meas, skill)
    assert any("without document feedback" in e for e in errs)


def test_validator_rejects_low_confidence_meets_and_bad_result(skill, clean):
    report, meas = clean
    _finding(report, "G1")["result"] = "meets"
    _finding(report, "T1")["result"] = "pass"
    errs = validate(report, meas, skill)
    assert any("low-confidence" in e for e in errs)
    assert any("invalid result 'pass'" in e for e in errs)


def test_validator_rejects_verdict_without_value(skill):
    ms = good_measurements()
    ms["T1"] = {"value": None, "provenance": "missing"}
    meas = make_meas(make_rep(measurements=ms))
    report = assess(meas, skill)
    f = _finding(report, "T1")
    f["result"], f["feedback"] = "meets", None
    assert any("verdict without a measured value" in e for e in validate(report, meas, skill))


def test_validator_rejects_rep_mismatch(skill, clean):
    report, meas = clean
    report["reps"].pop()
    assert "Report reps don't match the measured reps." in validate(report, meas, skill)


# Regression: bug found by the test agent, fixed (validator crashed on source_pages=None).
def test_validator_reports_null_source_pages_instead_of_crashing(skill, clean):
    report, meas = clean
    _finding(report, "D1")["source_pages"] = None
    assert any("cites pages" in e for e in validate(report, meas, skill))


# 8. Provenance of every finding -----------------------------------------------------------------

def test_every_finding_cites_criterion_pages_and_has_uncertainty(skill):
    ms = good_measurements()
    ms["D1"], ms["B1"] = _obs(0.0), _obs(0.24)  # cannot_assess and a near-limit meets
    meas = make_meas(make_rep(1, measurements=ms), make_rep(2), make_rep(3, hip_gap=0.4, shoulder_gap=0.4))
    report = assess(meas, skill)
    pages = {c["id"]: set(c["source_pages"]) for c in skill["criteria"]}
    for rep in report["reps"]:
        assert [f["criterion"] for f in rep["findings"]] == ALL_CRITERIA
        for f in rep["findings"]:
            assert f["source_pages"] and set(f["source_pages"]) <= pages[f["criterion"]]
            assert f["uncertainty"]["level"] in ("low", "medium", "high")
            if f["result"] == "cannot_assess":
                assert f["uncertainty"]["level"] == "high"
            if f["result"] == "does_not_meet":
                assert f["feedback"]["cue"] and f["feedback"]["cue_pages"]
    assert _finding(report, "B1")["uncertainty"]["level"] == "medium"
    assert _finding(report, "K1", rep=1)["uncertainty"]["level"] == "low"
