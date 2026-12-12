# Time Log

Time box: about 4–6 hours of build time. Times are IST (UTC+5:30) and are recorded as each block ends.

| # | Date | Start | End | Minutes | Phase | What was done |
|---|---|---|---|---|---|---|
| 1 | 2026-12-12 | 16:02 | 16:08 | 6 | Understand brief | Read the full 38-page PDF (brief and reference). Pulled out requirements, evaluation criteria, assessable vs non-assessable criteria and traps. Found the common-sample URL in the PDF's link annotations. |
| 2 | 2026-12-12 | 16:08 | 16:12 | 4 | Setup | Created a private GitHub repo `ai-squat-analysis` with README and .gitignore (PDF and videos kept out of git). |
| 3 | 2026-12-12 | 16:12 | 16:16 | 4 | Planning | Wrote `docs/PLAN.md`: architecture, skill format, criteria inventory, CV approach, UI flow, timeline, verification plan, risks. Set up the time, AI-usage and decision logs. |
| 4 | 2026-12-12 | 16:16 | 16:32 | 16 | Setup | Committed docs. Checked tools (picked Python 3.12 because MediaPipe has no 3.14 wheels). Made the $0-cost decision (D11). Scaffolded the React/Vite/Tailwind frontend (builds) and the FastAPI skeleton. Installed backend packages. |
| – | 2026-12-12 | 16:32 | 18:40 | – | **Break (not counted)** | Away. The sample download had failed because the sandbox blocked YouTube DNS. |
| 5 | 2026-12-12 | 18:40 | 18:47 | 7 | Setup | Downloaded the common sample (allowed network for yt-dlp). Probed it (7.8 s, 1080×1920, 30 fps) and looked at a frame strip. Smoke test: backend `/api/health` OK and serves the frontend. Fixed a duplicate OpenCV install. Found that MediaPipe 0.10.35 has no `solutions` API. |

**Total so far: 37 min**

## Phase budget vs actual

| Phase | Budget | Actual |
|---|---|---|
| 0 Setup, understanding & planning | 0:20 | 0:37 (over by 17 min: tool and network issues) |
| 1 Skill | 0:45 | |
| 2 CV pipeline | 1:30 | |
| 3 Assessment | 0:45 | |
| 4 Frontend | 1:00 | |
| 5 Verify, deploy, docs | 0:55 | |
| **Total** | **5:15** | |
