# Build Note: Squat Check

A consumer web app. Upload a side-view barbell squat video and get per-rep feedback.
- **Overlay:** joints, bar path and midfoot are drawn on the video, synced to playback.
- **Findings:** each rep is checked against a 35-page coaching document. Every finding cites the document's pages.
- **Honesty:** when the video can't show something, the app says "can't be judged" rather than guessing.

**Live app:** https://known-chart-annex-activity.trycloudflare.com (free tunnel to my laptop, D36; offline as of 2026-12-22).
**Sample demo, always on:** https://squat-check-demo.vercel.app (stored result, no uploads, D40).

Supporting records:
- [Time log](TIME_LOG.md)
- [AI usage and mistakes caught](AI_USAGE.md)
- [Decisions](DECISIONS.md)
- [Skills used](SKILLS_USAGE.md)
- [Evidence](EVIDENCE.md)
- [Market check](MARKET_CHECK.md)
- [Deploy](DEPLOY.md)

## 1. Architecture

```
video ──► ffmpeg normalise (≤1280 px, 30 fps, H.264)
      ──► MediaPipe Pose (heavy, CPU) + plate tracking (Hough circles)    ┐ code MEASURES
      ──► reps (hip-height peaks) ──► 10 body-relative measurements/rep   ┘ (no thresholds)
                     each value tagged observed / estimated / missing
      ──► rule engine reads skill/squat-standard/criteria.json             ─ the SKILL JUDGES
          (thresholds, pages, quotes, cues, decision logic)
      ──► validator: citations ⊆ criterion pages, values == measurements,  ─ a VALIDATOR GUARDS
          P1/G1 rules, every failure has a cue, every finding has uncertainty
      ──► report.json + frames.json ──► React UI (canvas overlay synced to the video)
```

- **The skill is data** (`skill/squat-standard/`: `SKILL.md` for people and agents, `criteria.json` for the app). Changing a rule is a one-line edit to the skill file; `POST /api/jobs/{id}/reassess` re-applies it to stored measurements in about 0.5 s without reprocessing the video. This is rehearsed for the live review (D27).
- **Units are body-relative** (thigh, foot and torso lengths), so no pixel-to-centimetre calibration is needed.
- **Honest by construction:**
  - Points hidden behind the plate are marked *estimated*, and an estimated input gives "can't be judged" (D24, D25).
  - Depth has an uncertainty band wider than the disagreement measured between two pose models (D22).
  - Gaze can never "meet", and bar placement is indicator-only (D18).
  - Footage checks gate the whole rep: not side-on (D29), camera not level, lifter too small in the frame, or a "plate" track that doesn't stay with the shoulder (D34). All of these were added because the difficult videos produced **confident wrong verdicts** before them ([EVIDENCE.md](EVIDENCE.md)).
- **Safe to put online:**
  - Uploads are refused from their declared size before the body is read.
  - ffmpeg is capped at 61 s with a timeout and reads local files only.
  - The queue is capped, and videos are deleted after 24 h.
  - Every fix was re-tested with the security reviewer's own attack files (D30, D31).
- **Stack:** FastAPI, a single worker thread and a job queue (D26), JSON files on disk with no database, and React + TypeScript + Tailwind. All of it ships as one Docker image.

## 2. Time

**Total logged: see [TIME_LOG.md](TIME_LOG.md)** (about 5 h of the 4–6 h box).
- Two blocks were Claude chat on a phone while the laptop was off: the skill draft and product thinking.
- Deploying took 81 min, mostly sign-ins and two hosts that did not work out: AWS would have cost money (paid plan, $0 credits), and the new Hugging Face account had a free CPU quota of 0 (D35, D36).
- In Phases 3–5, background agents ran in parallel with my own work. Their wall-clock time overlaps mine and is not double-counted.

## 3. Costs

| Item | Cost |
|---|---|
| Running the app (rules assessor, MediaPipe on CPU, Docker on a free host) | **$0** |
| Per video analysed | **$0** (CPU time only: about 7× the video length on a laptop CPU) |
| Optional AI assessor (Claude Opus 5.5, structured output; designed, *not built*) | about $0.10–0.15 per video at $4 / $20 per million tokens, if added |
| Building it | Claude Code / Claude chat subscription time; no API spend |

D11 records the $0 choice: the free rule engine reads the same skill file an AI assessor would, and the validator is already written so it can guard an AI assessor's output.

## 4. Trade-offs (what I chose and what it costs)

| Choice | Gain | Cost |
|---|---|---|
| Rules engine instead of an LLM judging each rep | $0, deterministic, instant re-check, testable (100 tests) | Explanations are templated; a new criterion needs a small code addition |
| "Can't be judged" whenever an input is hidden or borderline | Every verdict can be defended | On the common sample, 10 of 20 findings are "can't be judged" (the shoulder and face are behind the plate) |
| MediaPipe heavy, CPU only | Free, runs anywhere | About 7× real time; a 60 s video takes several minutes |
| Plate as the bar marker (Hough circle) | Works with no training data | The centre is about 0.2 foot lengths off the hub; this raises B1 uncertainty but never changes the verdict (D28) |
| Joint centres as stand-ins for the hip crease and top of the kneecap | No custom model | Depth near parallel is unjudgeable, which is why the band is 0.15 |
| One worker, files on disk | Free hosting, every result inspectable | One analysis at a time; storage is temporary on free hosts |
| Footage guards (level, size, plate plausibility) | No confident wrong verdicts on the bad footage tested | More "can't be judged"; limits set on a handful of videos |

## 5. Evidence summary

- **Common sample:** 2 reps; 6 meet, 4 don't meet, 10 can't be judged.
  - Fails: bar forward of midfoot and a drifting bar path.
  - Meets: knees, heels, no pause.
  - Can't be judged: depth is borderline, and the shoulder and face are behind the plate.
- **Mirrored copy:** 20 of 20 verdicts identical.
- **Dark, 240p, tilted and feet-cropped copies:** after the guards, no confident wrong verdict. Each says why it can't judge. One remaining knee verdict on the dark copy is flagged as close to the limit.
- **Second real lifter** (different person, gym, 640×480, high-bar style): 8 squats, plus the unrack counted as a false rep (blocked). Every rep blocked by the camera-level guard, which misread the shoe on a level camera. With that guard relaxed, the pose put the knee about 65 px off while still marked confident, so some verdicts would have been wrong. Blocking was right, but by luck of the measure: the honest finding is that no guard checks the knee directly.

Full tables and images: [EVIDENCE.md](EVIDENCE.md).

## 6. How AI was used, and mistakes caught

- **Main tools:** Claude Code (Opus 5.5) for the build, plus a Claude chat session on a phone for the skill draft.
- **Parallel agents** wrote the frontend and the 92 rule tests, and did the Docker image, the security review and the market check. Each owned separate files, and I verified their output myself against the real backend.
- **25 mistakes caught** are logged with how each was found ([AI_USAGE.md](AI_USAGE.md)). The ones that would have reached users:
  - A false "heels rising" on the sample, in two different forms (found by checking raw points, then by the mirror test).
  - Confident wrong verdicts on bad footage (found by the difficult videos).
  - A validator that would crash on a bad AI report (found by the test agent).
  - A 200 KB file that could stall the server for hours (found by the security agent).
  - A market scan whose two main differentiators were false (found by the market-check agent).

## 7. Pitch claims we can make (verified in [MARKET_CHECK.md](MARKET_CHECK.md))

1. Every finding cites the page of the coaching document it comes from.
2. Change a rule and every rep is re-checked instantly; the reviewer can see the new threshold.
3. Free, in the browser, no install.

**Not to claim:** "only app with depth and bar path", "competitors never show uncertainty", any accuracy comparison, "replaces a coach".

## 8. What is not done / next

- **Claude assessor adapter:** designed (D8) but not built, keeping running cost at $0 (D11). The skill and the validator are ready for it.
- **More real lifters:** one second lifter so far ([EVIDENCE.md](EVIDENCE.md)). Next: 20+ reps labelled by a coach to tune the app-assumption thresholds, a plausibility check on the knee point, unrack/re-rack rejection, and camera level from scene lines instead of the shoe.
- **Permanent hosting:** the Docker image is verified and already uploaded to a Hugging Face Space; it starts once the account gets free CPU quota. An Oracle Always Free ARM setup is ready too (`deploy/oracle-cloud-init.sh`), waiting for free capacity (D39). Until then the link is a tunnel that only works while my laptop runs the app ([DEPLOY.md](DEPLOY.md)).
- **Front view:** knees out, stance and toe angle need it (listed in the app as "can't be judged from a side view").
- **Later scope from the product thinking:** add-weight verdict per profile, onboarding questions, proportions card.
