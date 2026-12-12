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

## 2. Delegated to AI

- Extracting and summarising the PDF (brief plus the 35-page reference)
- Repo scaffolding (git init, GitHub repo creation)
- Drafting the build plan and criteria inventory

## 3. Inspected and verified by me / with checks

- PDF text extraction: the first tool attempt failed (no PDF renderer installed). Fell back to `pypdf`. Output was cut off at page 30, so pages 30–38 were extracted again to avoid missing the "Important Things You're Going to Do Wrong" checklist (ref p.35).
- The common-sample link isn't visible in the extracted text ("View squat video on YouTube"). The URL was pulled from the PDF's link annotations: `https://youtube.com/shorts/TRvg083BrXY`.
- Repo visibility checked through `gh repo view` → `PRIVATE`.

## 4. Mistakes / failures caught and corrected

| # | What went wrong | How it was caught | Fix |
|---|---|---|---|
| 1 | PDF read was silently cut off at ~60 KB (stopped mid page 30) | Noticed the output ended mid-sentence on page 30 of 38 | Re-extracted pages 30–38 separately |

_(More to come during the build. The most important ones will be bad landmark placement, wrong rep counts, or unsupported thresholds slipping into findings.)_

## 5. Selected prompts / agent traces

Added as the build goes on.
