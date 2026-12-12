# Build log: AI squat analysis assignment

All times are IST (UTC+05:30). Keep adding to this file in every session (Claude Code or chat).
**Total time** = sum of the session durations below. Report this as the "actual time spent".

## Session log

| # | Date | Start | End | Where | Duration | What happened |
|---|------|-------|-----|-------|----------|---------------|
| 1 | 2026-12-12 | see Claude Code log | — | Claude Code (laptop) | — | Started with the skills and the custom development. Logged in Claude Code, not here. |
| 2 | 2026-12-12 | 17:26 | 18:47 | Claude chat (mobile) | 1 h 21 min | Laptop off, so work moved to chat. Turned the reference PDF into the agent skill (`squat-skill/SKILL.md` + `criteria.json`) and created this log and the handoff note. |

## My inputs (timestamped)

| Time (IST) | Input / decision by me | Why it matters |
|---|---|---|
| 2026-12-12 17:26 | Laptop went off mid-build. I moved the work to the Claude mobile app instead of stopping, and asked for the work to come out as files that Claude Code can pick up. | Shows I kept the build moving when the tools changed. |
| 2026-12-12 17:26 | Asked for a timestamped log of my own inputs plus decision notes for the reviewers. | The assignment asks for actual time and an account of AI use. This log is that evidence. |
| 2026-12-12 17:32 | Reported the Claude Code session status: work started with the skills and the custom development. _(details pending)_ | Records that the skill-first approach was chosen from the start, before the app code. |
| 2026-12-12 17:41 | Set the scope: this chat logs only its own session, and its output must not disrupt the code in progress. The handoff is reference-only; Claude Code compares, reports and merges only with my approval. | Protects work in progress; changes stay deliberate and checked. |
| 2026-12-12 17:43 | Asked to check whether anyone already builds something like this (market scan). Result in `MARKET_SCAN.md`. | Feeds the 5-min customer pitch and the commercial-judgment part of the evaluation. |
| 2026-12-12 17:49 | Proposed a feature: personalised range based on body proportions (bone lengths, height, weight), plus exercises to improve range. Decided: the depth standard stays fixed as the document requires; proportions are measured from the video and shown as context labelled "app extension"; drills come from the document first. Roadmap item, not core scope. See `FEATURE_IDEA_PERSONAL_RANGE.md`. |
| 2026-12-12 17:52 | Gave real gym context: the standard bar is 20 kg and plates are added on top. Decided: the upload form asks for bar weight (default 20 kg, editable) + plates (+ optional 1RM). Load changes only how certain the bar-over-midfoot finding is, never the pass/fail threshold, because the document ties precision to load relative to 1RM, not to a kg number. Added to `criteria.json` → `user_inputs`. | Uses domain knowledge from real gyms to close a gap in the document (the light-load nuance) without inventing a rule. |
| 2026-12-12 18:00 | Proposed three user levels: beginner (empty bar), intermediate (adding plates and deciding whether to go heavier), experienced (refining at heavy loads). Found the "add weight or not" decision is directly supported by the document (p.19: too heavy for depth = too heavy; p.33: add even jumps until form would change, then three sets across, with jump sizes). Added `progression_guidance` to `criteria.json`. Level changes only emphasis and wording, never thresholds. | Turns the analysis into a decision the user acts on today, which is a clear customer value, and stays grounded in the document. |
| 2026-12-12 18:02 | Asked for an honest rating of my ideas. Result: add-weight decision 9/10, load input 8/10, personalised range 6/10 (roadmap). Build order agreed: core flow → load input → add-weight verdict → personalised range only if time remains. | Shows I asked for critical feedback and prioritised by the time box, not by enthusiasm. |
| 2026-12-12 18:07 | Proposed a few clarifying questions at the start so the advice fits the person. Decided: one skippable screen, no login for the prototype. Three profile questions (experience, known 1RM, bar weight) and two per-video questions (plates added, bar position). Each question must change the analysis or wording; none changes pass/fail. Height, weight and goal are roadmap-only. Added `user_inputs.onboarding_questions` to `criteria.json`. | Fixes the weak spots of the earlier ideas (unknown 1RM, level detection) while keeping the required upload flow fast. |
| 2026-12-12 18:10 | Asked what more could be done from mobile and what needs my input. Listed the remaining submission pieces and the open inputs (what's built, times, AI mistake caught, costs, deadline). | Checking the submission list against the brief before the deadline. |
| 2026-12-12 18:47 | Back on the laptop. Closed the mobile session and moved the chat outputs into the project for Claude Code to review. | Mobile session total: 1 h 21 min. | Product thinking that differs from competitors, kept within the brief's "no unsupported rules" constraint. |

## Key decisions (for reviewers)

1. **The skill is data, not code.** Standards live in `criteria.json`, and the app reads them at runtime. Changing a rule,
   for example in the live review, means editing one JSON field with no code change. Every result records the skill version.
2. **Every criterion cites reference pages** (pages 1-35, mapped from combined PDF page − 3).
3. **Document rules are kept apart from app assumptions.** The document gives almost no numbers ("about 45°",
   "just a little forward", no bar/midfoot tolerance). Every pass/fail threshold is tagged
   `origin: app_assumption`, and the UI must say so. Nothing is presented as a document rule unless the document says it.
4. **The side-view limits are stated up front.** 10 criteria can be measured from the side (3 of them only partly or with low confidence),
   and 9 document items can't be checked from this angle (knees out, stance, toe angle, flat back, grip, breath, unrack, rack height,
   programming). They appear as "not checked from this camera angle", not as made-up findings.
5. **Proxy honesty for depth.** The document defines depth as the hip crease below the top of the patella. Pose models give joint
   centres, not the crease or the patella top. So depth uses an uncertainty band, and any result inside the band is `cannot_assess`.
6. **Nuance carried over from the document.** At light loads the bar may sit forward of midfoot and still be stable (ref p.8), so midfoot
   results are marked less certain when the load is unknown.
7. **Gaze and bar placement cannot pass on weak evidence.** They can only be flagged as clearly wrong, or marked `cannot_assess`,
   because head angle is not gaze and the scapula cannot be seen.

## AI usage notes

- **Delegated:** extracting the PDF into a structured skill (Claude, chat session 2).
- **Inspected / to verify:** _fill in: e.g. checked each page citation against the PDF; checked landmark overlay on common sample frames._
- **Mistake caught and corrected:** _fill in a real one from the build (e.g. a threshold the AI presented as a document rule, a wrong page number, a landmark on the wrong side)._

## Open items / known limitations
- Every `app_assumption` threshold needs checking against the common sample and one difficult video.
- Bar tracking method: _fill in (detector / plate tracking / manual seed)_.
- Costs: _fill in build cost and cost per video_.
