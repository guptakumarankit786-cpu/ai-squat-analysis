# Build Plan — AI Squat Analysis

Target: an end-to-end working web prototype in about 5 hours of build time. Accuracy and honest evidence matter more than polish.

Page references below are **reference pages** (combined PDF page − 3).

---

## 1. Guiding principles

1. **Code measures, the agent judges, a validator guards.** Computer vision code produces measurements with confidence labels. The embedded agent applies the skill (rules file) to those measurements. A validator rejects any finding that is malformed or uncited, or that uses a threshold the skill doesn't contain.
2. **"Cannot assess" is a first-class result.** If the video quality checks fail, a landmark isn't visible enough, the side view is wrong, or the document gives no checkable criterion, the result is *cannot assess*, with the reason.
3. **Document requirements and app assumptions are kept apart.** Every number is tagged either `source: document` (with page) or `source: assumption` (written down and labelled in the UI). The only numbers the document gives are: hip crease below the top of the kneecap, back angle "about 45°", toes out "about 30°", and gaze 4–5 ft ahead.
4. **The skill is data.** Editing `skill/squat-standard/criteria.json` changes the assessment without code changes. A "Re-assess" button re-runs only the assessment on stored measurements, so a rule change shows up in seconds (useful for the live review).
5. **Observed vs estimated is visible everywhere.** Overlays use solid lines for observed points and dashed lines or hollow markers for estimates and interpolations. Every finding carries a confidence level.

---

## 2. Architecture

```
Browser (React + Vite)
  upload ─► POST /api/jobs ───────────────┐
  poll   ─► GET  /api/jobs/{id}           │
  player ◄─ GET  /api/jobs/{id}/video     │   FastAPI (single Python service, also serves the built frontend)
  overlay◄─ GET  /api/jobs/{id}/frames    │
  report ◄─ GET  /api/jobs/{id}/report    │   Background worker (thread) per job:
  re-run ─► POST /api/jobs/{id}/reassess  │    1 normalise     ffmpeg → H.264, fixed rotation, 30 fps, ≤720p
                                          │    2 quality gate  duration, resolution, person found, side view, full body in frame
                                          │    3 pose          MediaPipe Pose Landmarker (VIDEO mode) + visibility scores
                                          │    4 bar           plate detection + tracker, shoulder proxy as fallback
                                          │    5 reps          hip-height signal → reps, bottom frames
                                          │    6 measure       angles and positions per rep, with confidence
                                          │    7 assess        agent (Claude) + skill → findings; validator
                                          └──► 8 store         job folder: video.mp4, frames.json, measurements.json, report.json
```

- **Backend:** Python 3.11, FastAPI, MediaPipe, OpenCV, NumPy/SciPy, ffmpeg, Pydantic, the `anthropic` SDK.
- **Frontend:** React, Vite and Tailwind. A `<video>` element with a `<canvas>` overlay, synced per frame with `requestVideoFrameCallback`.
- **Job state:** JSON files on disk plus an in-memory status table, with no database. That's enough for a prototype.
- **Deploy:** one Docker image (FastAPI serves the built frontend), on Hugging Face Spaces (Docker, free CPU tier with enough RAM for MediaPipe). Fallback: run it locally with `docker run`.

### Embedded agent
- **Cost mode (decision D11):** the default is `ASSESSOR=rules`, a free deterministic engine that reads the same skill and fills findings and feedback from the skill's cues. `ASSESSOR=claude` (needs `ANTHROPIC_API_KEY`) turns on the AI agent described below. Both go through the same validator, and the UI shows which mode produced the report.
- **Model:** `claude-opus-5-5` with structured output via `client.messages.parse()` and a Pydantic `Findings` schema, adaptive thinking at effort `medium`, and server-side refusal fallbacks enabled.
- **Input:** `SKILL.md` and `criteria.json` (the skill), plus `measurements.json` (per-rep evidence with frame numbers, timestamps, values and confidence).
- **Output:** per-rep findings and an overall summary.
- **Validator (code):**
  - the rule id exists in the skill
  - the cited pages match the skill
  - the result is one of the three allowed values
  - the timestamp exists
  - any number quoted comes from the measurements or the skill
  - for rules with a deterministic check, the agent's verdict must match the code's verdict; on a mismatch the code's verdict wins and the finding is flagged
- **No API key:** a deterministic template fallback produces the same findings without prose. This is disclosed in the UI.
- **Cost estimate:** about 10k input tokens and 3–5k output and thinking tokens per video, so roughly **$0.10–0.15 per video** at Opus 5.5 prices ($4 / $20 per million tokens). Sonnet 5.5 would be about half that. Computer vision runs on CPU at no extra cost.

---

## 3. The skill (`skill/squat-standard/`)

Adopted from the Claude chat session (see `chat-session-notes/`, decision D19). It replaces the YAML version planned earlier.

- `SKILL.md`: rules for the agent. The document is the only source of standards, there are three results, `cannot_assess` beats made-up precision, document rules and app assumptions stay apart, every finding cites evidence, feedback uses the document's own cues, side-view limits are listed once, and the light-load nuance (ref p.8) applies. It also has the per-rep procedure, the summary order, the finding schema and a changelog.
- `criteria.json`: the machine-readable rules the app loads at analysis time. Its `version` is recorded with every result. It holds:
  - `criteria`: per criterion an ID, source pages, a short quote, the document's threshold, side-view assessability, the measurement, decision logic, `assumptions` (each with an `origin`) and the cue with pages
  - `video_requirements`, `confidence_floor`, `user_inputs` (load and optional onboarding questions)
  - `progression_guidance`: the add-weight verdict (PG1-PG5)
  - `not_assessable_side_view` (9 items) and `common_errors_map` (ref p.35)

### Criteria inventory (from `criteria.json` v0.1.2)

| ID | Criterion | Ref pages | Side view | App-assumption threshold |
|---|---|---|---|---|
| D1 | Depth: hip crease below the top of the kneecap | 2, 15, 17 | ✅ | uncertainty band 0.15 thigh lengths (widened from 0.05, see D22) → inside the band = cannot assess |
| B1 | Bar over the middle of the foot | 8, 9, 11, 32 | ✅ | tolerance 0.25 foot lengths (doc gives none); lower certainty if load unknown |
| B2 | Vertical bar path | 6, 11 | ✅ | horizontal range 0.25 foot lengths; tracking gaps over 20% → cannot assess |
| A1 | Back angle about 45° at the bottom | 11, 22, 32, 33, 35 | ✅ | ±10° band; high-bar note (ref p.14) |
| F1 | Feet flat, heels down | 22, 24 | ✅ | heel rise 0.08 foot lengths |
| T1 | No pause at the bottom | 16, 32 | ✅ | dwell 0.3 s |
| K1 | Knees just a little forward of the toes | 22, 17 | ⚠️ partial | 0.3 foot lengths forward |
| H1 | Hip drive: hips lead, not the chest | 22, 23, 32, 35 | ⚠️ partial | back angle opens > 10° in the first third of the rise |
| G1 | Eyes down, chin down | 23, 24, 26, 32, 35 | ⚠️ low confidence | can only fail (head up > 15°) or be cannot assess, never pass |
| P1 | Low bar placement | 13, 29, 30, 35 | ⚠️ low confidence | indicator only; the standard itself is cannot assess |

Not checked from a side view (listed once in the summary): knees out, stance width, toe angle, flat back, grip and wrists, breath, unracking, rack height, programming.

---

## 4. Computer vision details

- **Visible side:** whichever side (left or right) has the higher average landmark visibility.
- **Side-view check:** the left and right hips and shoulders should overlap horizontally (small x-gap compared with torso length). Otherwise the result is *cannot assess, camera not side-on*.
- **Smoothing:** Savitzky–Golay filter. Frames with low visibility are dropped; gaps of up to N frames are interpolated and marked *estimated*.
- **Midfoot:** midpoint of the heel and toe landmarks (an estimate).
- **Scale:** if a plate is detected, use the standard 45 cm plate diameter (an **assumption**) to convert pixels to cm. Otherwise report values as a percentage of thigh length.
- **Bar tracking:**
  1. Find a large circle (the plate) near the shoulders in early frames (Hough transform).
  2. Track it with OpenCV's CSRT tracker.
  3. Sanity-check that it stays a steady distance from the shoulder.
  4. If any of these fail, use the shoulder landmark as a stand-in, labelled *estimated (shoulder proxy)*.
- **Rep detection:** smooth the hip's height, find troughs with enough depth relative to thigh length, and pair each with the standing positions before and after it. The deepest frame is the bottom.
- **Kneecap top estimate:** the knee landmark is the joint centre, so the top of the kneecap is offset upward by a fraction of thigh length (an **assumption**, documented). That's why borderline depth goes to *cannot assess*.

---

## 5. Frontend (consumer flow)

1. **Upload screen:** drag-and-drop plus filming guide (side-on, camera at hip height, whole body and plates in frame, one lifter). Accepts mp4/mov/webm, ≤ 60 s, ≤ 100 MB. Shows a real upload progress bar. Two optional, skippable questions per video: plates added (kg) and bar position (low / high / not sure). They change certainty and wording only, never pass/fail.
2. **Processing screen:** live steps (normalising → finding the lifter → tracking bar → counting reps → assessing). Failures show the reason and what to do.
3. **Results screen:**
   - **Top:** overall summary (reps found, key issue, overall verdict), plus a badge saying the assessment is based on the reference document.
   - **Left:** video with overlay toggles (skeleton, bar path, angles, midfoot line) and rep markers on the timeline; clicking a finding jumps to its frame.
   - **Right:** findings grouped by rep, colour-coded (meets / doesn't meet / cannot assess). Each shows the measured value, confidence, source pages and feedback.
   - **"What we can't see"** section listing the criteria a side view can't assess.
   - **Disclosure footer:** what's estimated or assumed, and the agent mode (Claude or deterministic fallback).
4. **Skill viewer:** a read-only page showing the rules and their citations, with a "Re-assess" button.

---

## 6. Timeline (about 5 h 15 m)

| # | Phase | Time | Done when |
|---|---|---|---|
| 0 | Setup: download the common sample (yt-dlp), find one difficult video, scaffold backend and frontend | 0:20 | Both videos local; hello-world runs |
| 1 | Skill: merged from the chat session (`criteria.json` + `SKILL.md`), citations checked against the PDF | 0:45 (mostly done in the chat session) | Every criterion has pages, assessability and cues ✅ |
| 2 | Computer vision pipeline: normalise, quality gate, pose, reps, measurements, bar tracking | 1:30 | `measurements.json` for the sample; landmarks checked by eye on bottom frames |
| 3 | Assessment: agent call, schema, validator, fallback, re-assess | 0:45 | Valid findings JSON; rule edit changes output |
| 4 | Frontend: upload, status, player with overlay, findings, skill page | 1:00 | Full flow on a fresh upload |
| 5 | Verification + deploy + docs | 0:55 | Evidence screenshots, build note, AI log, hosted link |

## 7. Verification plan (evidence for the submission)

- **Common sample:**
  - check the rep count by hand
  - screenshot the bottom frame of each rep with landmarks, and check depth by eye
  - overlay the bar path and compare it with the plate centre at 5 sample frames
  - for every finding, check the citation against the PDF
- **Difficult video (front-on, cropped feet, or occluded):** expect clear "cannot assess" results, not invented numbers.
- **Rule-change test:** change one rule (for example the back-angle wording or the depth criterion) → Re-assess → show the before/after difference.
- **Grounding audit:** script that lists every number in the findings and its source (measurement / document / assumption).

## 8. Submission artefacts

- `docs/BUILD_NOTE.md`: architecture, choices, time, costs, trade-offs, limitations
- `docs/AI_USAGE.md`: what was delegated and inspected, plus at least one real mistake caught
- `docs/EVIDENCE/`: screenshots and JSON outputs for the sample and the difficult video
- `README.md`: setup steps and environment variable names (`ANTHROPIC_API_KEY`)

## 9. Later scope (only after the core flow works)

In this order:
1. Add-weight verdict (`progression_guidance`)
2. One-screen profile questions (experience, 1RM, bar weight)
3. Read-only "your proportions" card

Personalised range stays roadmap only (`chat-session-notes/FEATURE_IDEA_PERSONAL_RANGE.md`).

## 10. Risks and fallbacks

| Risk | Fallback |
|---|---|
| Bar tracking unreliable | Shoulder proxy, labelled as an estimate; optional user click on the plate in the first frame (disclosed manual assist) |
| Common sample can't be downloaded | Report it and use a substitute side-view video |
| Hosting runs out of memory or is slow | Local Docker launch with the constraint explained |
| MediaPipe install problems on Windows | Run the backend in Docker from day one |
| The sample is a high-bar squat | Assess against the document's low-bar standard; BARPOS-01 and BACK-01 explain the difference rather than hiding it |
