# Decision Log

Key decisions, the alternatives considered, and why. This is the "judgment" evidence for reviewers.

| # | Date | Decision | Alternatives | Why |
|---|---|---|---|---|
| D1 | 2026-12-12 | Plan the full build before writing code | Start coding the skill straight away | The time box is short and failure modes (bar tracking, invented thresholds) are expensive to discover late |
| D2 | 2026-12-12 | Web app (React + FastAPI) | Android / iOS | Fastest path to a hosted link reviewers can open; Python has the best CV tooling |
| D3 | 2026-12-12 | Code measures → agent judges using the skill → validator guards | Let the LLM watch the video and judge directly | LLM vision judgments aren't reproducible or measurable; the brief values defensible evidence over confident claims |
| D4 | 2026-12-12 | Skill = `SKILL.md` + `rules.yaml` with page citations, a `side_view` tag and a separate `assumptions` block | Hard-coded rules in Python | The brief needs a skill that is inspectable and updatable without code changes; reviewers may change a rule live |
| D5 | 2026-12-12 | Any number not in the document is tagged `source: assumption` and labelled in the UI | Pick "reasonable" thresholds silently | The brief forbids presenting unsupported thresholds as document requirements |
| D6 | 2026-12-12 | Borderline measurements → "cannot assess" | Always force pass/fail | "An unassessable result is preferable to invented precision" (brief p.2) |
| D7 | 2026-12-12 | Synced canvas overlay instead of re-rendered video | Burn annotations into an mp4 | Lets the user switch layers on and off, is faster to process, and is explicitly allowed by the brief |
| D8 | 2026-12-12 | Claude Opus 5.5 with structured output, plus a deterministic fallback | Smaller model only / no LLM | Best reasoning for mapping evidence to rules at about $0.10–0.15 per video; the fallback keeps the app working without a key |
| D9 | 2026-12-12 | Single Docker image on Hugging Face Spaces | Separate frontend/backend hosts | One deploy unit; free CPU tier has enough RAM for MediaPipe |
| D10 | 2026-12-12 | Keep the reference PDF and videos out of git | Commit everything | Third-party copyrighted content; repo size |
| D11 | 2026-12-12 | **$0 running cost for now.** Default assessment mode is a free rule engine driven by the same skill file. The Claude agent is a pluggable adapter, switched on only when `ANTHROPIC_API_KEY` is set. Free hosting tier, CPU-only CV, ffmpeg and yt-dlp from pip (no paid services). | Claude on by default; a paid GPU host | My constraint: show the work at no cost first and decide on paid parts later. The skill stays the single source of truth for both modes, so switching the AI on changes the wording of explanations, not the verdicts. The build note will give an estimated cost per video for AI mode. |
