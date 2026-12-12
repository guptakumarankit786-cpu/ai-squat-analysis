# Evidence: common sample and difficult videos

All runs used the full pipeline, the rule engine and the validator with skill v0.1.4 (`python -m backend.scripts.evidence`). Images show the overlay at the bottom of rep 1, or mid-video when there are no reps.
- **Skeleton:** green = observed, yellow = estimated.
- **Magenta:** bar path. **Cyan:** midfoot line.

The difficult videos are made from the common sample, each changing **one thing** (D33). That means each has a known right answer: the verdicts should either not change, or turn into an honest "can't be judged".

| Video | What it tests | Reps | Meet / Don't / Can't judge | Right answer? |
|---|---|---|---|---|
| Common sample (7.8 s, 1080×1920) | Baseline | 2 | 6 / 4 / 10 | ✅ Checked by eye (below) |
| Mirrored (lifter faces right) | Facing-direction logic | 2 | 6 / 4 / 10 | ✅ **20 of 20 verdicts identical** to the original |
| Dark + noisy | Bar tracking and pose in poor light | 2 | 4 / 2 / 14 | ✅ after the fix: the false plate is rejected and bar criteria say "can't judge". ⚠️ The knee (K1) reads 0.35 vs 0.24 on the original and fails, labelled "close to the limit" |
| 240p, heavily compressed | Low resolution / far camera | 3 | 0 / 0 / 30 | ✅ after the fix: "lifter too small in the frame (thigh 29 px, needs 60)". Rep count is wrong (3 vs 2), but nothing is judged |
| Rotated 12° | Camera not level | 2 | 0 / 0 / 20 | ✅ after the fix: "camera isn't level (11°, limit 5°)" |
| Bottom 20% cropped (feet out of frame) | Missing body parts | 0 | – | ✅ "No assessable reps", with the 5 candidates set aside and their reasons |

| Common | Mirrored | Dark + noisy | 240p | Tilted 12° | Feet cropped |
|---|---|---|---|---|---|
| ![](evidence/common_sample.jpg) | ![](evidence/hard_mirrored.jpg) | ![](evidence/hard_dark_noisy.jpg) | ![](evidence/hard_lowres.jpg) | ![](evidence/hard_tilted.jpg) | ![](evidence/hard_feet_cropped.jpg) |

## Common sample, per rep

| Criterion (pages) | Rep 1 | Rep 2 | Why |
|---|---|---|---|
| D1 Depth (2, 15, 17) | can't judge (+0.01) | can't judge (+0.01) | The hip ends level with the knee, inside the ±0.15 thigh-length band; the pose joints aren't the hip crease and top of the kneecap (D22) |
| B1 Bar over midfoot (8, 9, 11, 32) | **doesn't meet** (0.41 forward) | **doesn't meet** (0.31 forward) | Tolerance 0.25 foot lengths (app assumption); load unknown |
| B2 Vertical bar path (6, 11) | **doesn't meet** (0.53) | **doesn't meet** (0.49) | The plate moved about half a foot length side to side |
| A1 Back angle (11, 22, 32, 33, 35) | can't judge | can't judge | The shoulder is behind the plate in about 95–100% of frames (D24, D25) |
| K1 Knees slightly forward (22, 17) | meets (0.24) | meets (0.23) | |
| F1 Heels down (22, 24) | meets (0.005) | meets (0.015) | After the foot-tilt fixes (AI_USAGE mistakes 14, 17) |
| H1 Hip drive (22, 23, 32, 35) | can't judge | can't judge | Needs the shoulder |
| T1 No pause (16, 32) | meets (0.20 s) | meets (0.23 s) | |
| G1 Gaze down (23, 24, 26, 32, 35) | can't judge | can't judge | Face behind the plate; never "meets" from head angle |
| P1 Bar placement (13, 29, 30, 35) | can't judge | can't judge | Indicator only: the bar appears at or above the shoulder point |

Progression: **hold this weight**. The bar drifted off midfoot, and the document asks for more precision as the load goes up (p.11).

## What the difficult videos changed in the app

Before the guards, three of the five difficult videos produced **confident wrong verdicts**:

| Video | Wrong verdict before the guard |
|---|---|
| Dark + noisy | "bar 2.06 foot lengths behind midfoot" (a background circle) |
| 240p | "not deep enough" on two reps |
| Tilted | "depth meets" (+0.22) |

The mirrored copy also exposed a second form of the heel artefact. Each guard is set between measured good and bad footage (D34):

| Guard | Good footage | Bad footage | Limit |
|---|---|---|---|
| Plate stays with the shoulder | 0.08–0.11 torso lengths | 0.94 (dark) | 0.4 |
| Camera level (standing foot line) | about 1° | 12° (tilted) | 5° (skill) |
| Lifter big enough (thigh length) | about 165 px | 29 px (240p) | 60 px (skill) |
| Heel rise confirmed by the ankle | ankle rises with a real lift | ankle still while the heel point rises | – |

## Limits of this evidence

- One real lifter, one camera and one gym. The variants test robustness to footage problems, not accuracy across people, bodies or loads.
- "Right answer" for the common sample means my visual check of the bottom frames, not a coach's labels. The next step is 20+ reps labelled by a coach.
- The guard limits were set on these same videos. They need checking on new footage.
- Processing speed: 46–100 s per 8 s clip on a 4-thread laptop CPU (heavy model, other jobs running); 157 s inside Docker; 90 s with the `full` model ([DEPLOY.md](DEPLOY.md)).
