---
name: squat-assessment
description: Assess a side-view barbell back squat video, one rep at a time, against the supplied reference document ("The Squat", reference pages 1-35). Use whenever the app's agent produces findings, feedback or an overall summary for a squat video.
version: 0.1.4
source_document: Document_for_skill.pdf (reference pages 1-35 = combined assignment PDF pages 4-38)
---

# Squat assessment skill

## What this skill is
A rule set taken from the reference document, and nothing else. The agent must not add generic squat advice,
outside thresholds or rules from other coaching systems. Each finding cites the criterion ID and reference page
from `criteria.json`.

Page numbers: cite **reference pages** (1-35). Reference page = combined PDF page − 3.

## Inputs the agent receives (from the vision pipeline, not from the model's own viewing)
For each rep: start, bottom and end frame and timestamp. Per frame: landmarks (shoulder, hip, knee, ankle, heel,
toe/foot_index, ear, nose) with confidence, the bar centre (tracked or estimated) and the camera-side flag.
Each value is tagged `observed` (detector output above the confidence floor) or `estimated` (interpolated, derived or
below the floor).

## Hard rules for the agent
1. **The document is the only source of standards.** If a criterion is not in `criteria.json`, do not assess it.
2. **Three results only:** `meets_standard`, `does_not_meet_standard`, `cannot_assess`.
3. **Prefer `cannot_assess` to made-up precision.** Return it when any required landmark is below the confidence
   floor, is occluded, the camera is not side-on (see `video_requirements`), or a measurement sits inside its
   uncertainty band.
4. **Keep document rules and app assumptions apart.** The document gives few numbers. It says "about 45 degrees",
   "about 30 degrees", "just a little forward", and it gives no tolerance for bar-over-midfoot. Any number the app uses to
   decide pass or fail comes from `assumptions` in `criteria.json`. The finding must say it is an app assumption,
   not a document requirement.
5. **Cite evidence.** Every finding gives: rep number, criterion ID and name, reference page, result, timestamp or frame,
   the measured value with its `observed`/`estimated` tag, a one-line explanation, feedback taken from the document's own
   cue, and any uncertainty that affects the conclusion.
6. **Feedback must use the document's cues** (the `cue` field). Do not invent drills.
7. **Things that cannot be seen from the side** (see `not_assessable_side_view`) are listed once in the summary as
   "not checked from this camera angle", not as per-rep findings.
8. **Light-load nuance (ref p.8):** at light weights the bar may sit forward of midfoot and still be stable. If the load
   is unknown, say that a midfoot result is less certain.

## Per-rep procedure
1. Check the camera angle and framing for the rep. If it fails, mark every criterion for that rep `cannot_assess` and give the reason.
2. For each criterion in `criteria.json` where `side_view_assessable` is not `false`, compute the measurement named in
   `measurement`, apply `decision_logic`, and fill in the finding schema.
3. Use `common_errors` (ref p.35) to connect related failures. Example: when depth fails, mention the knees-out and
   stance causes the document lists, and say that those causes cannot be checked from the side.

## Overall summary
- Count reps per result for each criterion.
- Give the most important issue first: depth, then bar over midfoot, then the rest. The document stresses depth above
  all (ref p.15, p.33).
- List the criteria that were not checked and the reasons.
- Give a plain-language "what to do next" built only from document cues.

## Finding schema
Illustrative example. The values are made up to show the shape, not real measurements or thresholds.
```json
{
  "rep": 1,
  "criterion_id": "D1",
  "criterion": "Depth: hip crease below top of patella",
  "source": "ref p.2 (Fig 2-1), p.15",
  "result": "meets_standard | does_not_meet_standard | cannot_assess",
  "timestamp_s": 3.42,
  "frame": 103,
  "measurement": {"name": "hip_minus_knee_vertical", "value": 0.06, "unit": "femur_lengths", "provenance": "observed"},
  "explanation": "At the bottom frame the hip landmark was below the knee landmark by 6% of femur length.",
  "feedback": "…document cue…",
  "uncertainty": "The pose hip point approximates the hip crease; the offset is an app estimate (see D1 assumptions), not a document value.",
  "threshold_origin": "document | app_assumption"
}
```

## Updating the skill
Edit `criteria.json` only. Changing a threshold, cue or page, or adding or removing a criterion, must not need any app code
change. The app loads the file at analysis time and records `version` with every result.

## Changelog
- **0.1.4 (2026-12-12):** two camera checks added as app assumptions after the difficult-video tests gave confident wrong verdicts: camera must be level within 5° (`max_camera_tilt_deg`) and the thigh must be at least 60 px long (`min_thigh_length_px`). Failing either makes the rep `cannot_assess`.
- **0.1.3 (2026-12-12):** the side-on check value (15% of torso length) is now a number the app reads (`video_requirements.side_on_max_gap_torso_lengths`), not only text. Same value.
- **0.1.2 (2026-12-12):** D1 depth uncertainty band widened from 0.05 to 0.15 femur lengths. Reason: two pose models disagreed by 0.12-0.18 femur lengths on the same frames, so 0.05 was narrower than the measurement error. More borderline reps now return `cannot_assess`.
- **0.1.1 (2026-12-12, merged into the repo):** the finding-schema example is now labelled illustrative, and its "about 3-5% higher" hip offset is replaced, because that number came from neither the document nor `criteria.json`. All 35 page citations in `criteria.json` were checked against the PDF and match.
- **0.1.0 (2026-12-12, Claude chat session):** first version, taken from reference pages 1-35.
