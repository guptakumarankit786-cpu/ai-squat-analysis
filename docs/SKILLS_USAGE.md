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
