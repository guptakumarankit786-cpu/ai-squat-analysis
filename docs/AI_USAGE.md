# How AI Was Used

Tool: Claude Code (Claude Opus 5.5) in the Claude desktop app.
This file records **my inputs** (prompts and decisions), **what I delegated**, **what I inspected and verified**, and **mistakes caught**. The brief asks for at least one meaningful mistake.

## 1. My inputs (prompts, in order)

| # | Time (IST) | My prompt / decision | What the AI did |
|---|---|---|---|
| 1 | 16:02 | "Go through [the assignment PDF]. I need to know: what I have to do, what they expect, anything to learn, anything important, your summary." | Read all 38 pages and produced a requirements breakdown and a criteria table (side-view assessable or not, with reference pages) |
| 2 | 16:08 | "First create a repo for this first and keep this private." | Created the private GitHub repo, README and .gitignore; checked that visibility = PRIVATE |
| 3 | 16:12 | Chose **"Plan full build first"** over jumping straight to the skill file | Wrote `docs/PLAN.md` |
| 4 | 16:14 | "Also track the time, my input and all the other stuff the organization requires to decide whether to invest in me." | Set up this file, `TIME_LOG.md` and `DECISIONS.md` |
| 5 | 16:18 | "Yes, commit and start" (Phase 0) | Committed docs; checked tools; created a Python 3.12 venv (MediaPipe has no 3.14 wheels) |
| 6 | 16:20 | "Make this as no-charge as of now; we can tell later." | Default assessment changed to a free skill-driven rule engine with Claude as an opt-in adapter (decision D11) |
| C1 | 17:26 | *(Claude chat, mobile)* Laptop went off mid-build. I moved the work to the Claude mobile app instead of stopping, and asked for the output as files Claude Code could pick up. | Kept the build moving when the tools changed |
| C2 | 17:26 | *(chat)* Asked for a timestamped log of my own inputs plus decision notes for the reviewers | Chat build log (merged here) |
| C3 | 17:32 | *(chat)* Told the chat session that work had already started in Claude Code. **Corrected during the merge:** the original note said the "skill-first approach was chosen from the start, before the app code". That was inaccurate. By then Claude Code had read the brief, created the repo, written the plan and scaffolded the app; the skill had not been started. | – |
| C4 | 17:41 | *(chat)* Set the scope: the chat logs only its own session, and its output must not disrupt the code in progress. The handoff is reference-only; Claude Code compares, reports and merges only with my approval. | Protected work in progress |
| C5 | 17:43 | *(chat)* Asked whether anyone already builds this (market scan) | `chat-session-notes/MARKET_SCAN.md`. Competitor names and prices are still **unverified** |
| C6 | 17:49 | *(chat)* Proposed a personalised range based on body proportions. Decided: the depth standard stays fixed, proportions are context labelled "app extension", drills come from the document first. Roadmap only. | `chat-session-notes/FEATURE_IDEA_PERSONAL_RANGE.md` |
| C7 | 17:52 | *(chat)* Real gym context: a standard 20 kg bar plus plates. Decided: ask for bar weight and plates (and optional 1RM). Load changes only the certainty of B1, never its threshold, because the document ties precision to load relative to 1RM. | `criteria.json` → `user_inputs.load` |
| C8 | 18:00 | *(chat)* Proposed three user levels (beginner, intermediate, experienced). Found the "add weight or not" decision is supported by the document (ref p.19, p.33). Level changes emphasis and wording only. | `criteria.json` → `progression_guidance` |
| C9 | 18:02 | *(chat)* Asked for an honest rating of my ideas: add-weight 9/10, load input 8/10, personalised range 6/10. Agreed the build order: core flow → load input → add-weight verdict → personalised range only if time remains. | Prioritised by the time box |
| C10 | 18:07 | *(chat)* Proposed a few clarifying questions up front. Decided: one skippable screen, no login, 3 profile and 2 per-video questions, none of which changes pass/fail. | `criteria.json` → `user_inputs.onboarding_questions` |
| C11 | 18:10 | *(chat)* Asked what else could be done from mobile and what needs my input | Submission checklist |
| 7 | 18:40 | "Please resume" (back on the laptop; the chat session ended at 18:40 for time-keeping, see the time log) | Retried the sample download with network allowed, probed the video, smoke-tested the backend, cleaned up dependencies |
| 8 | 18:49 | Copied the chat outputs into `chat-session-notes/` and asked Claude Code to compare, report, and change nothing until approved | Compared all files, checked all 35 citations against the PDF, found 4 errors and a 7-min time overlap |
| 9 | 18:52 | "Do needful!" (approved the recommended merge) | Merged the skill (v0.1.1 with fixes) and the logs; added 1 h 14 min |
| 10 | 18:57 | "Yes, start Phase 2" | Built the CV measurement pipeline; checked it by eye; fixed 3 bugs; compared pose models |
| 11 | 19:14 | **Decision:** "Widen to 0.15" (D1 depth band), chosen over keeping 0.05 | Skill bumped to v0.1.2 with the measured basis written into `criteria.json`; no code changed (D22) |
| 12 | 19:16 | "Use all the skills we have so it gives better output, and log how we used them" | Mapped the relevant skills to phases (not all; most are unrelated). Ran `code-reviewer` on the pipeline: 2 critical and 3 major issues fixed, 8 tests added. See `docs/SKILLS_USAGE.md` |
| 13 | 19:20 | "Yes, start Phase 3" | Rule engine (applies `criteria.json`), validator, job API; `fastapi-expert` skill loaded first |
| 14 | 19:24 | "use hive mind or the multiple agent to do it best and fast way!" | Ran 2 background agents in parallel with my API work: frontend (`react-expert`, `design:ux-copy`, `design:accessibility-review`) and rule tests (`test-master`). Each agent owned separate files. Chose agents over the `hive-mind` skill (consensus swarm: more cost than benefit for 3 independent pieces) |
| 15 | 19:37 | "Yes, start Phase 5" | 3 parallel agents (Docker image `devops-engineer`, `security-reviewer`, market check `competitive-brief`) while I ran the difficult-video evidence and drafted the build note |
| 16 | 20:22 | "I have a free AWS account" | Measured the Docker image capped at the free instance size (1 GB, 1 CPU): peak 338 MB, 4 min 39 s for the sample. Explained the CPU-credit and public-IP cost risks |
| 17 | 20:30–20:58 | "AWS (I'll log in)", then help signing in | Installed the AWS CLI and used its browser sign-in (no access keys). A read-only check showed the account is on the **paid plan with $0 credits**, so a server would cost about $0.40/day. Stopped and asked before creating anything |
| 18 | 20:59 | **Decision:** "Use Hugging Face (free)" | Prepared a deploy script that uploads only the 50 app files (no docs, logs, notes or tests). You signed in with a device code; I created the public Docker Space and uploaded (D35) |
| 19 | 21:15 | "Email confirmed" | Restarted the Space: still refused ("cpu-basic quota limit", limit 0). Checked no other Space was using the slot |
| 20 | 21:17 | **Decision:** "Yes, set up tunnel" | Installed `cloudflared`, opened a quick tunnel to the laptop app, ran the sample end to end over the public link (D36) |
| 21 | 21:45 | "How much time this is going to take ?" | Gave time per analysis (about 1–1.5 min per short clip) and the remaining work (45–60 min) |
| 22 | 21:50 | "Whats going on ?" | Checked the link and app were up; listed what was left |
| 23 | 22:00 | A YouTube link to a second lifter's side-view squat | Downloaded, analysed, checked by eye and by measurement (EVIDENCE.md, "Second real lifter") |
| 24 | 22:03 | "Also continue with 1,3 and 4" | README as the submission page, BUILD_NOTE updates, `docs/PITCH_AND_DEMO.md`, final check |
| 25 | 22:25 | **Decision:** "Lets do repo public" | Checked the full git history first (no secrets, no videos/PDF/models, commits use the GitHub no-reply email), then made the repo public (D38) |
| 26 | 12-12 22:23 | "what is one subagent and 2 background task are?", "SO I should now turf off the laptop ?", "and these running cost us a token ?" | Explained: the app and tunnel are local programs (no tokens); the laptop must stay on for the link |
| 27 | 12-12 22:27 | "now i want you to give me the links and other files that need to be share ? ALso draft a mail" (+ two edits: ask to share with the organisation; "tell them it was a ui issue") | Listed the deliverables and drafted the support email; you send it |
| 28 | 12-13 06:18 | "I can put in sleep ? or lock win+L ?", "I should not close the display ?" | Checked the power settings with you: lock is fine, sleep stops the link |
| 29 | 12-14 11:17 | "The site is live ?", then "I have shared old link, and we need that link only" | The first link had been deleted by Cloudflare and can't be recovered; made a new one |
| 30 | 12-14 11:40 | **Decision:** "yes go ahead" (free Oracle server, network with ports 80 and 22, start-up script) | You signed in and entered the MFA code; I set up the network with the OCI CLI and ran an automatic retry for the server (never got capacity) |
| 31 | 12-16 21:10 | **Decision:** "Keep laptop link" (over about $1 of AWS until the review) | Restarted the app and tunnel, updated the link in README and BUILD_NOTE (D39) |
| 32 | 12-22 about 12:52 | "Open the tool!", "Also I have a vercel account, should i add that ?", "Lets add this on vercel ? will this wrok ?", then **Decision:** "Yes, set it up" | Opened the app locally and found the tunnel link down. Explained that uploads can't run on Vercel but the stored sample can; built, tested and published the sample demo (D40) |
| 33 | 12-22 about 13:28 | **Decision:** "Commit and push", then "Start both" (app and a new public link) | Pushed the demo. The app was already running, so started only a new tunnel, independent of the chat session; sent a test upload through the public link and updated the link in README and BUILD_NOTE |

## 2. Delegated to AI

- Turning the reference PDF into the agent skill (`SKILL.md` + `criteria.json`), done in a Claude chat session on mobile
- Extracting and summarising the PDF (brief plus the 35-page reference)
- Repo scaffolding (git init, GitHub repo creation)
- Drafting the build plan and criteria inventory

## 3. Inspected and verified by me / with checks

- PDF text extraction: the first tool attempt failed (no PDF renderer installed). Fell back to `pypdf`. Output was cut off at page 30, so pages 30–38 were extracted again to avoid missing the "Important Things You're Going to Do Wrong" checklist (ref p.35).
- The common-sample link isn't visible in the extracted text ("View squat video on YouTube"). The URL was pulled from the PDF's link annotations: `https://youtube.com/shorts/TRvg083BrXY`.
- Repo visibility checked through `gh repo view` → `PRIVATE`.
- **Pipeline on the common sample (heavy model), checked on the overlay images:**
  - **Reps:** 2 found, bottoms at 2.17 s and 6.33 s, matching the video.
  - **Pose:** detected in 100% of frames.
  - **Midfoot line:** halfway between the toe and heel points. ✓
  - **Hip and knee:** points sit on the joints. At the bottom they are about level (D1 +0.008 / +0.012 thigh lengths), so depth is borderline.
  - **Bar:** the plate was found in 89% of frames and the bar path follows it. On a zoomed bottom frame the bar marker is about 15–20 px (about 0.2 foot lengths) up and right of the true hub, probably because the body covers part of the plate edge. **This is a known precision limit for B1/B2.**
  - **Hidden points:** the shoulder, ear and nose are behind the plate in almost every frame, so they're correctly marked *estimated*.
- **Speed (this laptop, CPU):** the heavy model takes 56 s for the 7.8 s sample (about 7× real time); the full model takes 30 s.
- **Skill citations:** all 35 page citations in `criteria.json` (criteria, cues, progression rules and the not-assessable list) were checked against the PDF text using reference page = PDF page − 3. All match. Quotes were spot-checked word for word (D1, B1, B2, G1, P1, PG1).
- Common sample checked visually (frame strip at 7 timestamps). Observations that drive the design:
  - Static camera, true side view, lifter faces **left** (first noted as "right"; corrected after the overlay check, see mistake 11), full body and feet visible, 2 reps.
  - **The plate hides the head, shoulders and arms for most of the lift**, so the shoulder point (needed for back angle) will be *estimated*, not observed.
  - The torso looks fairly upright at the bottom, so this **may be a high-bar squat**. The reference standard is low-bar; the report must say so rather than hide it.
  - The large plate should make bar tracking by circle detection workable.

## 4. Mistakes / failures caught and corrected

| # | What went wrong | How it was caught | Fix |
|---|---|---|---|
| 1 | PDF read was silently cut off at ~60 KB (stopped mid page 30) | Noticed the output ended mid-sentence on page 30 of 38 | Re-extracted pages 30–38 separately |
| 2 | Requirements pinned `opencv-python-headless`, but MediaPipe brings its own `opencv-contrib-python`, so two `cv2` packages were installed (4.10 and 5.1) | `pip list` after the install showed both | Removed the extra pin; requirements now rely on MediaPipe's OpenCV |
| 3 | Risk caught before coding: the usual (and AI-default) `mp.solutions.pose` API doesn't exist in MediaPipe 0.10.35 | Checked `hasattr(mediapipe, "solutions")` → False | Phase 2 will use the Tasks `PoseLandmarker` API with a downloaded `.task` model |
| 4 | **The chat-generated skill example contained an invented number**: "the hip point may sit about 3-5% higher". It isn't in the document or in `criteria.json`. This is exactly the "unsupported threshold" the brief warns about. | Cross-checked every number in `SKILL.md` against the PDF and `criteria.json` during the merge review | Replaced the number and labelled the example as illustrative (skill v0.1.1) |
| 5 | The chat build log said "3 criteria partial / low confidence"; `criteria.json` has 4 (K1, H1, G1, P1) | Counted `side_view_assessable` values by script | Corrected in the merged decision log (D15) |
| 6 | The chat build log claimed a "skill-first approach from the start", which doesn't match what happened (plan → scaffold → skill) | Compared the claim with the Claude Code time log and commits | Corrected in the merged inputs (row C3) |
| 7 | The chat session (17:26–18:47) overlapped the Claude Code block that started at 18:40, so adding both would double-count 7 min | Compared the two timelines | Counted the chat session as 17:26–18:40 (1 h 14 min) |
| 8 | **Bar tracking locked onto background circles.** The first version picked the Hough circle *closest to the shoulder*, so the bar path wandered over the gym behind the lifter. B1 came out as "bar 1.4 foot lengths behind midfoot" and B2 as a 2.6 foot-length range, both physically implausible. | Numbers looked impossible, so I drew the bar path on the frames: the path wasn't on the plate. A per-frame circle test showed OpenCV's *strongest* candidate was the plate in all 3 sampled frames. | Pick the strongest candidate that fits the previous position and running plate radius. Re-checked by eye: the path now follows the plate. B1 is now about +0.3 to +0.4 foot lengths (bar slightly forward). |
| 9 | **Occluded points reported as "observed".** MediaPipe gave the shoulder, ear and nose high visibility while the plate covered them, so the back angle (A1) and head pitch (G1) would have been presented as observed facts. | Noticed on the overlay that the "observed" shoulder sat on the plate hub | Any point inside the detected plate disk is now downgraded to *estimated*. On the common sample the shoulder is observed in only 0–5% of rep frames, so A1, H1, G1 and P1 are now honestly *estimated*. |
| 10 | **Tracking noise counted as reps.** On the feet-cropped test video the pipeline found 5 "reps" (one lasting 0.37 s) instead of 2, each with nonsense values (heel rise 3.8 foot lengths). | Rep count didn't match the video | Reps now need ≥ 0.8 s and ≥ 60% confident hip and knee frames. Rejected candidates are reported with a reason. On the cropped video all 5 are rejected, which will produce "no assessable reps". |
| 11 | **My own visual note was wrong.** After the first look at the sample I wrote that the lifter faces right; they face left. The code (toe-vs-heel direction) was right. | The overlay images | Corrected in section 3. It's a reminder to verify my own observations as well as the AI's. |
| 12 | **The skill's depth band (0.05 thigh lengths, set in the chat session) is narrower than the measurement error.** The heavy and full pose models disagree on D1 by 0.12–0.18 thigh lengths on the same frames, which flips rep 1 from "cannot assess" to "does not meet". | Ran both models on the same video and compared | Kept the heavy model as default (more accurate). I decided to widen the band to 0.15 (skill v0.1.2, D22). |
| 13 | **Two critical bugs found by the `code-reviewer` skill** in code I had already checked by eye: (a) B1 max-over-rep could return an arbitrary frame when a midfoot point was NaN; (b) WebM / VFR uploads would be wrongly rejected as "too short". Visual checks on one good video can't reveal either. | Structured review with the skill | Fixed, with regression tests that fail on the old code (`docs/SKILLS_USAGE.md` entry 1) |
| 14 | **False "heels rising" on the common sample (F1).** The measured heel rise (0.09–0.10 foot lengths) would have failed both reps. Before writing the rule I checked the raw points: the heel point rose 11 px while the toe point sank 10 px *below the floor*, which is impossible, so the model was tilting the foot, not the heel lifting. | My check of raw points before trusting a measurement | F1 now subtracts any toe sink; the sample reads 0.003 / 0.023 (heels down, matching the video). The raw value is kept in the report for inspection |
| 15 | **Three bugs in my rule engine, found by the parallel test agent** (`test-master`): the validator crashed on null citations, which defeats the guard meant to catch a bad AI report; a bar exactly over midfoot was described as "behind"; and B2 judged a missing value. I wrote the engine 10 minutes earlier and it had passed my sample run. | Independent agent writing boundary and tampering tests without seeing my reasoning | All fixed; the 3 tests now guard them (100/100 pass) |
| 16 | **Paraphrase presented as a quote.** The frontend labelled the app's own progression advice "The coaching document's rule:", so a reviewer could read my wording as the document's. | My review of the agent's UI against the real report | Relabelled "Based on the coaching document's rules:"; real quotes stay in quotation marks with page numbers |
| 17 | **My first heel-rise fix was incomplete.** It subtracted toe sink, which fixed the common sample, but the mirrored copy showed the same artefact in a different form: heel point up 20 px, toe not sinking, ankle not moving. That gave a false "heels rising" (0.18). | Mirror test: flipping a video must not change any verdict | F1 now counts heel rise only as far as the ankle also rises (a real lift pivots the foot on its ball). Both versions now read heels down (≤ 0.04); a regression test covers a real lift and the artefact |
| 18 | **A cheap denial of service I didn't think of.** A 200 KB file with a faked length header would have tied up the single worker for hours, and oversized uploads were read in full before being refused. | Parallel `security-reviewer` agent, which built the attack files | Fixed and re-tested with the same files (SKILLS_USAGE entry 5) |
| 19 | **The pitch's market claims were wrong.** The phone-chat scan missed a free browser competitor, and its two main differentiators don't hold. | Parallel `competitive-brief` agent checking every claim on the web | The pitch uses only the 3 verified claims in `docs/MARKET_CHECK.md` |
| 20 | **I told you the AWS CLI wasn't installed when it was.** I checked only the all-users install folder; winget had put it in the per-user folder. | A file search after the install "failed" | Found it at `%LOCALAPPDATA%\Programs\Amazon\AWSCLIV2`. Lesson: search, don't assume one path |
| 21 | **Deployed before checking the host's quota.** I uploaded to Hugging Face before checking the new account could run a free CPU Space (limit 0). Nothing was lost, but it cost a round trip with you. | The Space's runtime error after upload | Fallback tunnel; the Space stays uploaded for a retry |
| 22 | **My first diagnosis of the second lifter was incomplete.** I said the foot points were misplaced; the overlay image showed the pose knee was also about 65 px off, still marked confident. | Drawing the overlay at the bottom of a rep instead of reasoning from numbers | EVIDENCE.md states the knee problem and that no guard checks the knee directly |
| 23 | **An unverified claim in the demo script.** I wrote that a broken rules file is reported by the validator on the results page. It isn't: a JSON typo makes the re-check fail with an error and the old results stay. | Reading `skill.py`, the reassess endpoint and the UI's error path before committing | Corrected the script to what the code does |
| 24 | **I tried to type into Oracle's browser terminal (Cloud Shell) by simulated keys.** Symbols didn't arrive, so commands came out broken. | The garbled commands on screen | Switched to the OCI command-line tool on the laptop with a browser sign-in |
| 25 | **I ran the app and tunnel as programs tied to this chat session.** When the session restarted, both stopped and the public link died without warning. | A routine check found the link down | Restarted them and updated the docs. The link still changes whenever the session or laptop restarts; noted in D39 |
| 26 | **The demo's rules file was out of date.** `public/demo/skill.json` was still skill v0.1.3 while the stored report used v0.1.4, so the public demo would have shown old rules. | Read the version on the Rules page while testing the demo build, before publishing | Regenerated it from the current skill; checked that the published file matches |

_(More to come during the build. The most important ones will be bad landmark placement, wrong rep counts, or unsupported thresholds slipping into findings.)_

## 5. Selected prompts / agent traces

Added as the build goes on.
