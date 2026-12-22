# Squat Check: per-rep barbell squat feedback

Upload a side-view video of a barbell squat set and get:
- an annotated replay: joints, bar path and midfoot drawn on the video, with reps marked
- per-rep findings checked against a 35-page coaching document, each one citing its pages
- a plain "can't be judged from this video" wherever the footage can't show something, instead of a guess

**Sample demo (always on):** https://squat-check-demo.vercel.app
(a stored analysis of the common sample video plus the Rules tab, hosted on Vercel; no uploads)

**Live app, with uploads:** https://therefore-knight-deutsch-embassy.trycloudflare.com
(a free tunnel to the app running on my laptop; see [Deploy](docs/DEPLOY.md). It works only while the laptop is running it. If it doesn't open, use the sample demo above and I'll send the current link.)

## Submission

| Item | Where |
|---|---|
| App links | above |
| Repo | https://github.com/guptakumarankit786-cpu/ai-squat-analysis (public) |
| Skill (the coaching document as a reusable, inspectable skill) | [`skill/squat-standard/`](skill/squat-standard/): `SKILL.md` + `criteria.json`, every rule with page numbers |
| Build note: architecture, time, costs, trade-offs | [docs/BUILD_NOTE.md](docs/BUILD_NOTE.md) |
| AI usage, with mistakes caught | [docs/AI_USAGE.md](docs/AI_USAGE.md) |
| Evidence: common sample + difficult videos (incl. a second real lifter) | [docs/EVIDENCE.md](docs/EVIDENCE.md) |
| Pitch and demo script | [docs/PITCH_AND_DEMO.md](docs/PITCH_AND_DEMO.md) |

## Structure

```
skill/      The coaching document as a skill: rules, thresholds, page citations, cues
backend/    FastAPI app: video → pose + bar tracking → reps → measurements → rule engine → validator
frontend/   React app: upload → progress → annotated video + per-rep findings; Rules tab shows the skill
docs/       Build note, evidence, AI usage, decisions, time log, deploy
```

## Run it locally

```bash
py -3.12 -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
# pose model weights (free, from Google's MediaPipe model storage; not committed)
curl -L -o backend/models/pose_landmarker_heavy.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
cd frontend && npm ci && npm run build && cd ..
# app (UI + API) on http://localhost:8000
backend/.venv/Scripts/python -m uvicorn backend.app.main:app --port 8000
# unit tests (101)
backend/.venv/Scripts/python -m pytest backend/tests -q
```
Or with Docker: see [docs/DEPLOY.md](docs/DEPLOY.md).

## Build records

- [Evidence](docs/EVIDENCE.md): common sample + difficult videos, with images
- [Deploy](docs/DEPLOY.md): Docker, the free tunnel, Hugging Face Spaces
- [Market check](docs/MARKET_CHECK.md): verified competitors and pitch-safe claims
- [Build plan](docs/PLAN.md)
- [Time log](docs/TIME_LOG.md): actual time per phase vs budget
- [Decision log](docs/DECISIONS.md): key choices and why
- [Skills usage](docs/SKILLS_USAGE.md): which Claude Code skills were used, what they found, what changed
