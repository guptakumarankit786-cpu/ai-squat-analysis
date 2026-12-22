# Deploying Squat Check

One Docker image runs everything: FastAPI (`backend.app.main:app`) serves the API under `/api` and the
built React app at `/`. The same image runs locally and on Hugging Face Spaces (free CPU tier). Cost: **$0**.

## What the image contains

- **Stage 1 (`node:22-slim`)**: `npm ci && npm run build` in `frontend/`, giving `frontend/dist`.
- **Stage 2 (`python:3.12-slim`)**:
  - `backend/requirements.txt` only (no dev or test deps).
  - OS libraries needed by OpenCV and MediaPipe: `libgl1 libglib2.0-0 libegl1 libgles2`. MediaPipe runs on the CPU delegate, so no GPU is needed.
  - Both MediaPipe pose models (`heavy`, `full`), downloaded during the build from Google's public model storage into `backend/models/`.
  - `backend/app`, `skill/squat-standard`, and the built frontend.
- Runs as non-root user `user` (uid 1000, the uid Hugging Face uses), from `/home/user/app`.
- Job files go to `DATA_DIR=/home/user/app/data` (writable by that user).
- `uvicorn` listens on `0.0.0.0:${PORT:-7860}`. The `HEALTHCHECK` calls `/api/health`.
- `.dockerignore` keeps out `.env*`, `*.mp4`/media, `samples/`, `data/`, `.venv`, `node_modules`, tests, docs and local model files.

### Environment variables

| Variable | Default | Meaning |
|---|---|---|
| `ASSESSOR` | `rules` | `rules` is free and deterministic. `claude` also needs `ANTHROPIC_API_KEY` (paid, about $0.10-0.15 per video). |
| `ANTHROPIC_API_KEY` | unset | Only for `ASSESSOR=claude`. Set it as a runtime **secret**. Never bake it into the image. |
| `POSE_MODEL` | `heavy` | `heavy` is more accurate. `full` is about 2-3x faster on a weak CPU. |
| `MAX_UPLOAD_MB` | `100` | Upload size limit. |
| `DATA_DIR` | `/home/user/app/data` | Where job folders are written. |
| `PORT` | `7860` | Port uvicorn listens on. |

## Run locally with Docker

```bash
docker build -t squat-check .
docker run -d -p 7860:7860 --name squat-check squat-check
# open http://localhost:7860
curl localhost:7860/api/health
```

Options:

```bash
# faster, slightly less accurate pose model
docker run -d -p 7860:7860 -e POSE_MODEL=full --name squat-check squat-check
# keep job results across container restarts
docker run -d -p 7860:7860 -v squat-data:/home/user/app/data --name squat-check squat-check
```

Smoke test with a real video (the job id comes from the first call):

```bash
curl -F file=@samples/common_sample.mp4 localhost:7860/api/jobs      # -> {"job_id": "..."}
curl localhost:7860/api/jobs/<job_id>                                # poll until "state": "done"
curl localhost:7860/api/jobs/<job_id>/report                         # per-rep findings
```

Stop and remove: `docker rm -f squat-check`. Roll back by running the previous image tag.

## Deploy to Hugging Face Spaces (free). You do these steps yourself.

1. Sign in at https://huggingface.co (a free account is enough). Then go to **New Space**.
2. Pick a Space name. **SDK: Docker** (template "Blank"). **Hardware: CPU basic (free)**. Choose Public or Private.
3. Clone the Space repo it creates. Use a Hugging Face access token with *write* scope as the git password:
   ```bash
   git clone https://huggingface.co/spaces/<your-username>/<space-name>
   ```
4. Copy the project into it: `Dockerfile`, `.dockerignore`, `backend/`, `frontend/`, `skill/`.
   Leave out `samples/`, `data/`, `.env`, `*.mp4`, `node_modules/`, `.venv/` and `backend/models/*.task`. The build downloads the models.
5. The Space's `README.md` **must** start with this front matter. Hugging Face reads it to know it's a Docker Space and which port to route:
   ```yaml
   ---
   title: Squat Check
   emoji: 🏋️
   colorFrom: blue
   colorTo: green
   sdk: docker
   app_port: 7860
   pinned: false
   short_description: Side-view squat video analysis with per-rep feedback
   ---
   ```
   Add your project description under the front matter. That file only goes in the Space repo. The project's own README can stay as it is.
6. Optional: in Space **Settings -> Variables and secrets**, add variables such as `POSE_MODEL=full`.
   Only if you want the Claude assessor: add `ASSESSOR=claude` as a variable and `ANTHROPIC_API_KEY` as a **secret**. That part is not free.
7. Push:
   ```bash
   git add . && git commit -m "Deploy Squat Check" && git push
   ```
   The Space builds the Dockerfile. The first build takes several minutes. Watch the **Logs** tab until it shows `Uvicorn running on http://0.0.0.0:7860`.
8. Open `https://<your-username>-<space-name>.hf.space`. Check `/api/health`, then upload a short side-view squat video.

Alternative to steps 3-4: keep the GitHub repo as the source and push to the Space as a second remote
(`git remote add space https://huggingface.co/spaces/<user>/<space>` then `git push space main`). In that case the
repo's own `README.md` must carry the front matter above.

## Public link from your own computer (free tunnel), used for the review

Used because the new Hugging Face account had a free CPU quota of 0 (D36).

1. Start the app (it serves the built frontend and the API on one port):
   ```powershell
   backend\.venv\Scripts\python -m uvicorn backend.app.main:app --port 8000
   ```
2. Install Cloudflare's tunnel tool once: `winget install Cloudflare.cloudflared`. No account is needed.
3. Open a quick tunnel and copy the `https://<random>.trycloudflare.com` link it prints:
   ```powershell
   & "C:\Program Files (x86)\cloudflared\cloudflared.exe" tunnel --no-autoupdate --url http://127.0.0.1:8000
   ```
The link works only while the laptop is awake and both commands are running, and it changes every time the tunnel restarts. Cloudflare can also delete a quick tunnel on its side: on 2026-12-14 the first link stopped with "Tunnel not found" while the laptop and app were fine, and only a new tunnel (new link) fixed it. Start it shortly before the review and keep the laptop plugged in. The upload size limit and the queue limit (5 jobs) still apply.

## Sample demo on Vercel (free, always on)

https://squat-check-demo.vercel.app is a static build of the frontend: one stored analysis and the Rules tab. It has no backend, so it
can't analyse new videos. Vercel doesn't suit the analysis itself: function requests are limited to about 4.5 MB, and
a job takes 1.5-3 minutes and keeps its queue and files on one machine.

```bash
cd frontend && npm run build:demo     # writes frontend/dist-demo
npx vercel login                      # once
npx vercel link --cwd dist-demo --project squat-check-demo   # after every build, which empties the folder
npx vercel deploy dist-demo --prod
```

- `public/demo/video.mp4` is not in git. Without it the build still succeeds, but the demo has no video.
- If the rules change, refresh `public/demo/skill.json` (the response of `/api/skill`) and `report.json` first.

## Free-tier constraints

- **CPU speed**: CPU basic is 2 vCPU and 16 GB RAM, shared and with no GPU. Pose estimation runs on every frame, so it is the slow part.
  Expect analysis to take noticeably longer than on a modern laptop (see the measured numbers below).
  `POSE_MODEL=full` is the main speed lever. Jobs run one at a time (single worker), and later uploads wait in a queue.
- **Sleeping Space**: a free Space goes to sleep after about 48 hours with no visitors. The next visit wakes it up, which takes roughly 30 s to a few minutes for a cold start.
- **Ephemeral storage**: the container disk is wiped on every restart, rebuild or sleep. Uploaded videos and reports in `DATA_DIR` disappear.
  This is acceptable for a demo. For persistence, add paid persistent storage (mounted at `/data`, then set `DATA_DIR=/data`) or an external store.
- **Public by default**: anyone with the URL of a public Space can upload videos. Make the Space private if that matters.
- **Cost**: $0 with `ASSESSOR=rules` on CPU basic. The only possible costs are opt-in: Claude API usage, or upgraded hardware or storage.

## Measured locally (Docker Desktop, this image)

Verified on 2026-12-12 with Docker 29.4 (Docker Desktop, WSL2) on an Intel i5-6300U laptop CPU (2 cores / 4 threads, from 2015):

| Check | Result |
|---|---|
| Image size | about 404 MB compressed (`docker image inspect` Size). About 1 GB unpacked. Most of it is OpenCV (about 315 MB), SciPy, NumPy, ffmpeg and MediaPipe. |
| First build | about 19 min, mostly the slow `apt`/`pip` downloads. Rebuilds that only change code take seconds. |
| Container user | `uid=1000(user)`. The `HEALTHCHECK` reports `healthy`. |
| `GET /api/health` | `{"status":"ok","assessor":"rules","skill_found":true}` |
| `GET /` | serves the built React app (`index.html` + `/assets/*`) |
| MediaPipe in slim image | runs on the CPU. No GPU or EGL errors. The only log noise is the harmless `absl::InitializeLog` warning. |
| `samples/common_sample.mp4`, `POSE_MODEL=heavy` | **157 s** upload to done, 2 reps, report validation passed |
| same video, `POSE_MODEL=full` | **90 s**, 2 reps, validation passed |

HF CPU basic (2 vCPU) should take a similar order of time. Expect roughly 1.5-3 minutes per short clip with `heavy`. Set
`POSE_MODEL=full` on the Space if the wait matters more than the last bit of landmark accuracy.
