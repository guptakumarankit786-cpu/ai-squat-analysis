# Pitch (5 min) and demo (10 min)

Claims used here are only the verified ones in [MARKET_CHECK.md](MARKET_CHECK.md) §3. Do **not** say "only app with depth/bar path", "competitors never show uncertainty", any accuracy figure, or "replaces a coach".

## Before the review (15 min ahead)

1. Laptop plugged in, sleep off.
2. Start the app and the tunnel ([DEPLOY.md](DEPLOY.md), "Public link from your own computer"). Copy the new `trycloudflare.com` link and send it to the reviewers.
3. Open `<link>/api/health` and check it says `"status":"ok"`.
4. Upload the common sample once so a finished result is ready. Keep that results tab open (`<link>/#/job/<id>`).
5. Open `skill/squat-standard/criteria.json` in an editor at the B1 rule (search `tolerance_foot_lengths`).
6. Have `samples/hard_second_lifter.mp4` ready in case there's no reviewer video.

## Pitch (5 min, to a lifter who trains alone)

**The problem (1 min).** You film your squat set because nobody is there to watch. Then you look at the video and can't tell what you're seeing. Is that deep enough? Is the bar drifting? A coach would tell you, but online coaching costs about $155–315 a month.

**What's out there (45 s).** Plenty of apps will now give your squat a score, and at least one free browser tool does it with no download. But a score you can't check is hard to trust. Where does "72/100" come from? Whose standard?

**What Squat Check does (1 min 30 s).** You upload a side-view video. You get your video back with your joints, the bar path and your midfoot drawn on it, rep by rep. Every finding on every rep says which page of a 35-page coaching document it comes from, so you, or your coach, can open that page and check. And when the video can't show something, for example your face is behind the plate, it says "can't be judged from this video" instead of guessing.

**Why you can trust it (1 min).** The coaching document is turned into a rules file anyone can read: the Rules tab shows every threshold and its page. Where the document gives no number, the app says it's an app assumption. If a rule changes, every rep is re-checked against the new rule straight away. It's free and runs in your browser.

**Where it goes next (45 s).** It's a free way to arrive at a coach, or your next session, with evidence instead of guesses. Next: a front-view mode for knees and stance, and checking the app against reps labelled by a coach.

## Demo (10 min)

| Time | Show | Say |
|---|---|---|
| 0:00–1:00 | Upload screen | The filming tips are the app's own requirements: side-on, whole body and the near plate in view, camera level. Upload a reviewer video now if they have one (it runs while I show the rest; about 1–1.5 min per 10 s of video). |
| 1:00–4:00 | Common sample results | Summary: 2 reps, 6 meet / 4 don't / 10 can't judge. Play the video: skeleton, bar path, midfoot line. Open B1 (bar over midfoot): "doesn't meet, 0.41 foot lengths forward", pages 8, 9, 11, 32, and the cue. Open A1: "can't be judged": the shoulder is behind the plate, so the app won't guess. Green = observed point, yellow = estimated. |
| 4:00–5:00 | Progression box | "Hold this weight for now", with the document's rule and page. The decision stays with the lifter. |
| 5:00–7:00 | **Live rule change** | Rules tab: B1 tolerance 0.25 foot lengths, marked "app assumption". In the editor change `tolerance_foot_lengths` to `0.45`, save. Back on the results tab click **Re-check with current rules**: about half a second, no video re-processing. B1 now meets on both reps (6 → 8 meet), and the rules version is shown. Change it back to `0.25` and re-check again. |
| 7:00–9:00 | Reviewer's video, or the second real lifter | Walk through what it judged and what it refused. For the second lifter: 8 squats plus the unrack, every rep blocked. Show the evidence image: the pose put the knee 65 px off while marked confident. Blocking was right, and I'll say plainly it was partly luck of which guard fired ([EVIDENCE.md](EVIDENCE.md)). |
| 9:00–10:00 | Build note | Architecture in one line: code measures, the skill judges, a validator guards. $0 to run. What's not done: Claude assessor (designed, not built, keeps cost at $0), front view, coach-labelled accuracy check. |

## If a reviewer changes a rule

Any threshold in `criteria.json` (`assumptions`, `doc_threshold` numbers, `video_requirements`) is read on every check. Edit, save, click **Re-check with current rules**. If the edit leaves a typo in the JSON, the re-check fails with an error and the previous results stay on screen: fix the file and click again. Every new report is also run through the validator (citations, values, uncertainty), and its result is stored in `report.json` under `validation`.

## Likely questions

- **How accurate is it?** Not measured against a coach yet; I won't quote a number. What's tested: identical verdicts on a mirrored video (20/20), and difficult footage gives "can't be judged" rather than confident wrong answers ([EVIDENCE.md](EVIDENCE.md)).
- **Why not an LLM to judge?** The rules engine is free, deterministic and reads the same skill file an AI assessor would. The validator is built to guard an AI assessor's output; the adapter is designed but not built (D8, D11).
- **Why is the link a tunnel?** AWS would have cost money on this account and the new Hugging Face account has no free CPU quota yet. The same Docker image is uploaded to a Space and will start once it has quota (D35, D36).
- **What breaks it?** A confident-but-wrong knee point on a large, clear video would pass the current guards. Unrack/re-rack dips can be counted as reps (so far they've been blocked by other guards).
