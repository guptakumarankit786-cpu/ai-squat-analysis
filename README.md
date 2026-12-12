# AI Squat Analysis

Upload a side-view video of barbell squats and get an annotated replay (joints, bar path, reps) plus per-rep feedback graded against a reference coaching document.

## Status

Work in progress — hiring assignment (time box ~4–6 hours).

## Planned structure

```
skill/      Document-derived agent skill (rules with source-page citations)
backend/    Video processing: pose + bar tracking, rep detection, measurements, assessment
frontend/   Upload → processing → annotated video → findings UI
docs/       Build note, AI-usage log, verification evidence
```

## Local setup (work in progress)

```bash
py -3.12 -m venv backend/.venv
backend/.venv/Scripts/python -m pip install -r backend/requirements-dev.txt
# pose model weights (free, from Google's MediaPipe model storage; not committed)
curl -L -o backend/models/pose_landmarker_heavy.task https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_heavy/float16/latest/pose_landmarker_heavy.task
# analyse a video from the command line (writes measurements + evidence images)
backend/.venv/Scripts/python -m backend.scripts.analyze <video.mp4> data/dev/<name>
# unit tests
backend/.venv/Scripts/python -m pytest backend/tests -q
```

## Build records

- **[Build note](docs/BUILD_NOTE.md)**: architecture, time, costs, trade-offs, evidence summary
- [Evidence](docs/EVIDENCE.md): common sample + difficult videos, with images
- [Deploy](docs/DEPLOY.md): Docker and Hugging Face Spaces
- [Market check](docs/MARKET_CHECK.md): verified competitors and pitch-safe claims
- [Build plan](docs/PLAN.md)
- [Time log](docs/TIME_LOG.md): actual time per phase vs budget
- [AI usage](docs/AI_USAGE.md): my prompts, what was delegated, what was verified, mistakes caught
- [Decision log](docs/DECISIONS.md): key choices and why
- [Skills usage](docs/SKILLS_USAGE.md): which Claude Code skills were used, what they found, what changed
