# Time Log

Time box: about 4–6 hours of build time. Times are IST (UTC+5:30) and are recorded as each block ends.

| # | Date | Start | End | Minutes | Phase | What was done |
|---|---|---|---|---|---|---|
| 1 | 2026-12-12 | 16:02 | 16:08 | 6 | Understand brief | Read the full 38-page PDF (brief and reference). Pulled out requirements, evaluation criteria, assessable vs non-assessable criteria and traps. Found the common-sample URL in the PDF's link annotations. |
| 2 | 2026-12-12 | 16:08 | 16:12 | 4 | Setup | Created a private GitHub repo `ai-squat-analysis` with README and .gitignore (PDF and videos kept out of git). |
| 3 | 2026-12-12 | 16:12 | 16:16 | 4 | Planning | Wrote `docs/PLAN.md`: architecture, skill format, criteria inventory, CV approach, UI flow, timeline, verification plan, risks. Set up the time, AI-usage and decision logs. |
| 4 | 2026-12-12 | 16:16 | 16:32 | 16 | Setup | Committed docs. Checked tools (picked Python 3.12 because MediaPipe has no 3.14 wheels). Made the $0-cost decision (D11). Scaffolded the React/Vite/Tailwind frontend (builds) and the FastAPI skeleton. Installed backend packages. |
| – | 2026-12-12 | 16:32 | 17:26 | – | **Break (not counted)** | Laptop off. The sample download had failed because the sandbox blocked YouTube DNS. |
| 6 | 2026-12-12 | 17:26 | 18:40 | 74 | Skill + product thinking (**Claude chat, mobile**) | Turned the reference PDF into the skill (`SKILL.md` + `criteria.json` v0.1.0). Market scan, load input, add-weight guidance, onboarding questions, personalised-range idea (roadmap). The chat log says it ended at 18:47; counted only until 18:40 because the Claude Code block below started then (no double counting). Source: `chat-session-notes/BUILD_LOG.md`. |
| 5 | 2026-12-12 | 18:40 | 18:47 | 7 | Setup | Downloaded the common sample (allowed network for yt-dlp). Probed it (7.8 s, 1080×1920, 30 fps) and looked at a frame strip. Smoke test: backend `/api/health` OK and serves the frontend. Fixed a duplicate OpenCV install. Found that MediaPipe 0.10.35 has no `solutions` API. |
| 7 | 2026-12-12 | 18:49 | 18:57 | 8 | Skill (merge) | Compared the chat output with the repo and reported gaps, conflicts and merge order. Checked all 35 citations against the PDF. After approval: merged the skill as v0.1.1 (removed an invented number), merged inputs and decisions (corrected 3 errors), updated the plan. |
| 8 | 2026-12-12 | 18:57 | 19:13 | 16 | CV pipeline | Built the measurement pipeline: ffmpeg normalise, MediaPipe Tasks pose (heavy), plate tracking, rep detection, 10 per-rep measurements with observed/estimated provenance, evidence images. Checked by eye on the common sample and fixed 3 bugs (bar locked onto background circles; plate-hidden points marked observed; noise counted as reps). Tested a feet-cropped video. Compared heavy vs full pose models (speed and depth disagreement). |
| 9 | 2026-12-12 | 19:13 | 19:16 | 3 | Skill (update) | My decision: widen the D1 depth band from 0.05 to 0.15 (skill v0.1.2), based on the measured model disagreement. Logs updated. |
| 10 | 2026-12-12 | 19:16 | 19:22 | 6 | CV pipeline (review) | Ran the `code-reviewer` skill on the pipeline: fixed 2 critical and 3 major issues, added 8 unit tests (3 fail on the old code), measured smoothing bias (negligible), re-ran the sample (unchanged). Started `docs/SKILLS_USAGE.md`. |
| 11 | 2026-12-12 | 19:22 | 19:30 | 8 | Assessment + API | Rule engine, validator, job API; F1 foot-tilt fix; end-to-end API run on the sample; live rule-change rehearsal (0.5 s). Parallel agents: tests (3 bugs found and fixed, 100/100 pass) and frontend (still running). |
| 12 | 2026-12-12 | 19:30 | 19:35 | 5 | Frontend | Reviewed the frontend agent's work (built in parallel 19:24–19:38); checked it against the real backend in the browser: live progress, results, overlay, re-check after a live rule edit. One wording fix. |
| 13 | 2026-12-12 | 19:35 | 20:19 | 44 | Verify, deploy, docs | 3 parallel agents (Docker image verified in a container; security review, 1 high + 3 medium issues fixed and re-tested; market check corrected the pitch). Made 5 difficult videos from the sample: they exposed confident wrong verdicts, so I added 3 footage guards (skill v0.1.4) and a second heel-artefact fix. Wrote EVIDENCE.md and BUILD_NOTE.md. |
| 14 | 2026-12-12 | 20:19 | 21:40 | 81 | Deploy | AWS: tested the image at the free size (1 GB, 338 MB peak); set up CLI browser sign-in; a read-only check found a paid plan with $0 credits, so stopped before creating anything. Hugging Face: deploy script (50 app files only), sign-in by device code, Space created and uploaded, but the account's free CPU quota is 0. Fallback: Cloudflare quick tunnel to the laptop; sample analysed end to end over the public link (79 s, same 6/4/10 result). |
| 15 | 2026-12-12 | 21:40 | 22:16 | 36 | Evidence, submission docs | Second real lifter (your YouTube link): 8 squats + unrack; every rep blocked by the camera-level guard on a level camera; proved by overlay that the pose knee was 65 px off, so blocking was right. Reworded the guard message. README rewritten as the submission page with the live link; BUILD_NOTE updated; pitch and demo script written; links and deliverables checked. |

Block numbers follow the order they were logged; rows are in time order.

**After submission (hosting upkeep only, not build time):**

| # | Date | Start (IST) | End (IST) | Min | What |
|---|---|---|---|---|---|
| 16 | 2026-12-12 | 22:20 | 22:35 | 15 | Questions on background tasks and cost; drafted support emails (not sent). |
| 17 | 2026-12-13 | 06:18 | 06:30 | 12 | Laptop power settings so the link survives a locked screen and closed lid. |
| 18 | 2026-12-14 | 11:17 | 12:55 | 98 | Cloudflare had deleted the first tunnel: new link. Oracle Always Free try: ARM Docker build (D39), start-up script, network created; the free ARM server was never available (40 automatic tries to 17:30). |
| 19 | 2026-12-16 | 21:05 | 21:15 | 10 | Chat session restart had stopped the app and tunnel: restarted, new link, docs updated. Decided to keep the laptop link for the review (D39). |
| 20 | 2026-12-22 | 12:52 | 13:28 | 36 | Opened the app; found the tunnel link down. Always-on sample demo built and published on Vercel (D40). Times approximate, including a short break when the app was closed. |

Upkeep total: 2 h 51 min.

**Total so far: 5 h 18 min** (Claude Code 4 h 4 min + Claude chat 1 h 14 min)

## Phase budget vs actual

| Phase | Budget | Actual |
|---|---|---|
| 0 Setup, understanding & planning | 0:20 | 0:37 (over by 17 min: tool and network issues) |
| 1 Skill | 0:45 | 1:25 (chat 1:14, which also covered product and pitch work, + merge 0:08 + band update 0:03) |
| 2 CV pipeline | 1:30 | 0:22 (measurements working, checked by eye and by code review + tests) |
| 3 Assessment | 0:45 | 0:08 (rules engine, validator, API, 100 tests; agents ran in parallel) |
| 4 Frontend | 1:00 | 0:05 of my time + the agent built it in parallel during Phase 3 (wall-clock overlap, not double-counted) |
| 5 Verify, deploy, docs | 0:55 | 2:41 (0:44 verify + docs; 1:21 deploy, most of it sign-ins and two hosts that did not work out; 0:36 second lifter + submission docs) |
| **Total** | **5:15** | **5:18** |
