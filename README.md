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

## Build records

- [Build plan](docs/PLAN.md)
- [Time log](docs/TIME_LOG.md): actual time per phase vs budget
- [AI usage](docs/AI_USAGE.md): my prompts, what was delegated, what was verified, mistakes caught
- [Decision log](docs/DECISIONS.md): key choices and why
