# How Claude Code Skills Were Used

Claude Code has packaged "skills": expert instruction sets such as a code-review checklist or a FastAPI playbook that the agent loads and follows.
At 19:16 I asked for the available skills to be used to improve the output, and for each use to be logged here.

**Approach:** use the skills that fit each phase, not literally all of them. Many installed skills (SEO, Shopify, finance, Kubernetes, Salesforce…) have nothing to do with this app and would only spend the time box. Every entry records: why the skill, what it was asked, what it found, what changed, and how the change was verified.

## Skill-to-phase map

| Phase | Skill | Why it fits | Status |
|---|---|---|---|
| Planning | `claude-api` | Choose the model, structured output and the per-video cost estimate for the optional AI assessor | ✅ Used (entry 0) |
| 2 CV pipeline | `code-reviewer` | Independent correctness pass over the measurement code before anything is built on it | ✅ Used (entry 1) |
| 3 Assessment + API | `fastapi-expert` | Upload / job / status endpoints, background processing, error handling | Planned |
| 3 Assessment + API | `test-master` | Tests that a rule change in `criteria.json` changes the verdict | Planned |
| 4 Frontend | `react-expert` | Upload flow, player with synced canvas overlay, findings panel | Planned |
| 4 Frontend | `design:ux-copy` | Plain-language wording for findings, "cannot assess" reasons and errors | Planned |
| 4 Frontend | `design:accessibility-review` | Colour-only status markers, keyboard use, contrast | Planned |
| 5 Verify / deploy | `webapp-testing` | Drive the real app in a browser: upload → result, on a new video | Planned |
| 5 Verify / deploy | `security-reviewer` | File-upload endpoint (size, type, path handling) | Planned |
| 5 Verify / deploy | `devops-engineer` | Docker image and free hosting | Planned |
| 5 Pitch | `product-management:competitive-brief` | Verify the unverified market scan from the chat session before it goes into the pitch | Planned |

## Log

### 0. `claude-api`: planning (2026-12-12, during planning)
- **Asked:** model choice, structured output and cost per video for the optional Claude assessor.
- **Output used:** `claude-opus-5-5` with `messages.parse()` structured output and adaptive thinking; $4 / $20 per million tokens gives about $0.10–0.15 per video. Used in PLAN §2 and decision D8.
- **Effect:** the cost figure later let me choose a free default (D11) knowing what turning the AI on would cost.

### 1. `code-reviewer`: Phase 2 pipeline (2026-12-12 19:16–19:22)
- **Asked:** review `backend/app/pipeline/*`, `skill.py` and the CLI for correctness bugs that would produce wrong measurements or wrong provenance labels.
- **How the skill shaped the review:** its workflow (state the intent → structure → details → tests → ranked report with praise and a verdict) forced a test check, which I'd otherwise have left to Phase 5.
- **Findings and what changed:**

| # | Severity | Finding | Fix | Verified by |
|---|---|---|---|---|
| 1 | Critical | B1 "max over rep" used `max()` on tuples that could contain NaN (missing midfoot), so it could return an arbitrary frame; it also had no provenance label | Only frames with a finite bar and midfoot count; provenance added | Unit test; fails on old code, passes on new |
| 2 | Critical | WebM / variable-frame-rate uploads report 0 frames to OpenCV, so the duration reads as 0 s and valid videos would be rejected as "too short" | Trust the source duration only when known; check again after normalising | Code path review (no WebM sample yet; to test in Phase 5) |
| 3 | Major | Bar tracker could never re-acquire the plate after a long loss (stale last position plus a 0.5-torso jump gate) | After 15 frames (0.5 s) without the plate, search again near the shoulder | Common sample re-run: identical results (89% plate detection) |
| 4 | Major | Facing direction silently became "left" when the feet were never found (`NaN >= 0` is False), so B1/K1/H1/G1 would use a guessed direction | Facing can be "unknown"; direction-based values then become *missing* | Unit test; fails on old code, passes on new |
| 5 | Major | No tests | `backend/tests/test_pipeline.py`: 8 tests (reps, noise rejection, provenance, facing, B1 max) | 8/8 pass; **3 fail on the pre-review code**, so they guard the fixes |
| 6 | Minor | Torso length comes from the few frames where the shoulder isn't behind the plate | Left as is (only used for P1 and the side-on check); noted | – |
| 7 | Minor | Smoothing might flatten the hip at the bottom and bias depth | **Measured instead of guessed:** raw vs smoothed D1 differ by ≤ 0.008 thigh lengths; the deepest raw frame is ≤ 0.017 deeper. Both far below the 0.15 band, so no change | One-off script on the common sample |

- **Praise recorded by the review:** ffmpeg runs without a shell (no injection), provenance flows through every measurement, the CV code holds no thresholds, and errors become user-readable messages.
- **Result:** common sample measurements unchanged after the fixes (D1 +0.008 / +0.012, B1 +0.41 / +0.31), and B1 max-over-rep now carries provenance.

### 2. `fastapi-expert`: Phase 3 job API (2026-12-12 19:20–19:28)
- **Asked:** design the job API: upload of up to 100 MB with optional answers, a CPU-heavy background job with progress, status polling, video with range requests, JSON results and a re-assess endpoint, on free single-process hosting with no database.
- **What I took from the skill:**
  - Pydantic V2 models for inputs and status (`plates_kg` bounded 0–1000, `bar_position` restricted to low / high / unsure).
  - The `Annotated` form/file parameters and `response_model`, so `/docs` documents the API.
  - Specific status codes: 202 accepted, 404 unknown job, 409 not ready, 413 too large, 415 wrong type.
  - Async, chunked upload streaming, which stops at the size limit instead of reading 100 MB into memory.
- **What I deliberately did not take:**
  - Async SQLAlchemy and JWT. There is no database or login by design (D26; free, inspectable files).
  - "Async for all I/O" does not apply to the analysis: it is CPU-bound, so it runs on one worker thread rather than in the event loop.
- **Security choices it prompted:**
  - The client's filename is never used as a path.
  - Job ids must match 32 hex characters, so a crafted id can't reach outside the jobs folder (tested: `../../etc` → 404).
  - Errors shown to users never include tracebacks; tracebacks go to `error.log` in the job folder.
- **Verified:** health, wrong file type (415), bad id (404), a real upload of the common sample to done in about 60 s, a video range request (206), and a validated report.

### 3. `test-master`: rule-engine tests (2026-12-12 19:24–19:31, background agent running in parallel)
- **Asked:** a background agent was told to use the skill to write `backend/tests/test_rules.py` only. It was told not to fix bugs, and to mark any it found as expected failures instead.
- **How the skill shaped the suite:**
  - Boundary values on both sides of every limit.
  - Error paths: missing or estimated data, an angled camera, zero reps, tampered reports.
  - Exact assertions, not truthy ones.
  - Synthetic data only, and a fresh copy of the skill for each test.
- **The key product property is tested:** editing the skill flips the verdict with no code change.
  - D1 band 0.15 → 0.005 turns 0.01 from cannot_assess into meets.
  - B1 tolerance 0.25 → 0.35 turns 0.30 from does_not_meet into meets.
- **Bugs found in my rule engine** (one test for each, all expected to fail at first):

| # | Severity | Bug | Fix |
|---|---|---|---|
| 1 | Medium | The validator **crashed** when a finding's pages were null (as an AI assessor could send), instead of rejecting it, so the guard itself would fail | Null and non-integer pages are now reported as errors |
| 2 | Low | A bar exactly over midfoot was described as "0.00 foot lengths behind midfoot" | Now "level with" |
| 3 | Low | B2 gave a verdict even when the bar-path value was marked missing | Now cannot_assess |

- **Result:** 92 new tests. After my fixes the expected-failure markers were removed, so they now guard the fixes. **100/100 tests pass.**

### 4. `react-expert`, `design:ux-copy`, `design:accessibility-review`: Phase 4 frontend (2026-12-12 19:24–19:40, background agent running in parallel)
- **Asked:** a background agent was given the API contract and real sample data, and built the frontend in `frontend/` only:
  - upload with two optional questions, live progress and queue position
  - a video player with the joint, bar-path and midfoot overlay synced to the video
  - per-rep finding cards with citations and uncertainty; clicking a card jumps to that moment in the video
  - a page showing the rules (the skill), and a demo mode
- **`react-expert`:**
  - Strictly typed components and an error boundary per screen.
  - Effects are cleaned up: polling stops when you leave the page, fetches are cancelled, and the drawing loop stops.
  - Lint caught a state update inside an effect, which was fixed.
- **`design:ux-copy`:** one consistent vocabulary ("meet / don't meet the standard / can't be judged from this video", "Coaching document pp. X"), and error messages that say what happened and what to do next.
- **`design:accessibility-review`:**
  - Results are shown as icon plus text, never colour alone.
  - Visible keyboard focus and buttons at least 44 px tall.
  - No animation when the user's system asks for reduced motion.
  - Progress is announced to screen readers.
- **My verification against the real backend** (the agent only had demo data):
  - Uploaded the sample through the API and watched live progress in the UI.
  - Results loaded, and at the bottom of rep 1 the overlay sits on the hip, knee, ankle and foot with the marker on the plate hub.
  - Edited the B1 rule in the skill and pressed **Re-check with current rules** in the UI: 6 meets became 8 with no video reprocessing. I then restored the rule.
- **One fix after review:** the progression box labelled the app's own advice as "The coaching document's rule:". It now says "Based on the coaching document's rules:", so a paraphrase can't be mistaken for a quote.
- **Known limits, noted rather than fixed:**
  - There are no component tests (no test runner, and no dependencies were added).
  - The native video controls cover the feet in the overlay while they are visible.

### 5. `security-reviewer`: upload API (2026-12-12 19:37–19:52, background agent; fixes by me 19:52–19:56)
- **Asked:** review only, for exploitable issues in an anonymous public video upload on a free single-instance host. The agent probed a local server it ran itself, with no external hosts.
- **Found:** nothing critical; 1 high, 3 medium and 4 low. Fixed and **re-tested against the agent's own attack files**:

| # | Severity | Issue | Fix | Re-test |
|---|---|---|---|---|
| H1 | High | A 200 KB WebM whose header claims 10 s but holds 1 h of video passed the length check and tied up the only worker for hours | ffmpeg `-t 61` cap + 300 s timeout + 4096² pixel cap | Same file now fails cleanly in 20 s; its video is deleted |
| M1 | Medium | The 100 MB limit was enforced only after the whole body had been received | Middleware refuses on `Content-Length` before reading the body | 30 MB to a 2 MB server: 413 with **0 bytes sent** (was 30 MB) |
| M2 | Medium | Uploaded videos of people were kept forever and rejected uploads left folders | 24 h retention sweep (`JOB_RETENTION_HOURS`); video deleted on failure; no folder for rejected uploads | Only the one accepted job folder was left after the probes |
| M3 | Medium | Queue unbounded | `MAX_QUEUE=5` checked before the upload is read; 503 "busy" | Unit-checked path |
| L1 | Low | The bundled ffmpeg (4.2) followed playlist references | `-protocol_whitelist file` | – |
| L2 | Low | `/api/health` revealed whether an API key is set | Field removed | Checked |
| L4 | Low | No security headers | `nosniff`, `no-referrer` | Seen in response headers |
| L3 | Low | Re-check can overwrite inputs if someone has the 128-bit job id | Accepted for the prototype | – |

- **Confirmed fine:** path traversal, command injection, CORS, XSS (no raw HTML anywhere), error leakage and job-id guessing.

### 6. `product-management:competitive-brief`: verifying the phone-chat market scan (2026-12-12 19:37–19:40, background agent)
- **Asked:** check every competitor, feature and price in `chat-session-notes/MARKET_SCAN.md` against the web, then write `docs/MARKET_CHECK.md` with pitch-safe claims.
- **What it changed:** the scan's two main differentiators were wrong.
  - It missed a free browser squat analyser (Roast My Squat).
  - "Everything in one flow" isn't unique: GymSpotter and WODVision already give per-rep feedback with bar path.
  - SquatEye *does* cite a standard (the IPF depth rule) and shows a BORDERLINE verdict.
  - Two apps in the scan were the same product, and human-coaching prices weren't backed by a current official source.
- **What still holds, and so are the only claims the pitch makes:**
  - Every finding is linked to a page of the coaching document.
  - A rule change re-checks every rep instantly.
  - It is free in the browser.
- **The "do not say" list:** "only app with depth and bar path", "competitors never show uncertainty", any accuracy comparison, "replaces a coach".

### 7. `devops-engineer`: Docker image for free hosting (2026-12-12 19:37–20:09, background agent)
- **Asked:** a Dockerfile and deploy notes for Hugging Face Spaces (free CPU, port 7860, non-root user) and for a plain `docker run`, verified by a real analysis inside the container. The agent was told to deploy nothing and create no accounts.
- **What the skill shaped:**
  - A multi-stage build: Node builds the frontend, then a slim Python runtime.
  - A non-root user (uid 1000), with only the data folder writable.
  - Pose models downloaded at build time, so no large files go into git.
  - A healthcheck and a strict `.dockerignore` (no `.env`, videos, samples, tests or docs).
- **Caught by the agent:** its first version changed file ownership across the whole app folder, which stored the 40 MB model files twice. Fixing it took the image from 441 MB to **404 MB**.
- **Verified inside the container:**
  - `/api/health` returns 200, the React app is served at `/`, and the healthcheck reports `healthy`.
  - The common sample came back with 2 reps and a validated report: **157 s with the heavy model, 90 s with the full model** on a 4-thread laptop CPU.
- **My follow-up:** set the page title (it was still the Vite default "frontend").
