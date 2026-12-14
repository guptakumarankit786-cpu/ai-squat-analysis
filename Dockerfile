# syntax=docker/dockerfile:1
# Squat Check: FastAPI backend + built React frontend in one image.
# Works on Hugging Face Spaces (Docker SDK, port 7860, uid 1000) and with plain `docker run -p 7860:7860`.

############################
# Stage 1: build the frontend
############################
FROM node:22-slim AS frontend
WORKDIR /build/frontend
COPY frontend/package.json frontend/package-lock.json ./
RUN npm ci --no-audit --no-fund
COPY frontend/ ./
RUN npm run build

############################
# Stage 2: Python runtime
############################
FROM python:3.12-slim AS runtime

# OS libraries needed by OpenCV (opencv-contrib-python, pulled in by mediapipe) and MediaPipe Tasks.
# MediaPipe runs on the CPU delegate; the GL/EGL libs are only needed so the shared objects load.
RUN apt-get update \
 && apt-get install -y --no-install-recommends libgl1 libglib2.0-0 libegl1 libgles2 \
 && rm -rf /var/lib/apt/lists/*

# Hugging Face Spaces runs containers as uid 1000; create that user and work from its home.
RUN useradd -m -u 1000 user
ENV HOME=/home/user \
    PATH=/home/user/.local/bin:$PATH \
    PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    PIP_NO_CACHE_DIR=1 \
    PIP_DISABLE_PIP_VERSION_CHECK=1 \
    PORT=7860 \
    ASSESSOR=rules \
    POSE_MODEL=heavy \
    MAX_UPLOAD_MB=100 \
    DATA_DIR=/home/user/app/data \
    MPLCONFIGDIR=/tmp/matplotlib
WORKDIR /home/user/app

# Python deps first (best layer caching). Installed system-wide as root; no dev/test deps.
COPY backend/requirements.txt backend/requirements.txt
# shortcut: MediaPipe 0.10.35 has no ARM (aarch64) build, so ARM hosts (Oracle Always Free) use 0.10.18,
# which has the same PoseLandmarker task; re-check the common sample when changing this.
RUN if [ "$(uname -m)" = "aarch64" ]; then sed -i 's/^mediapipe==.*/mediapipe==0.10.18/' backend/requirements.txt; fi \
 && pip install -r backend/requirements.txt

# MediaPipe pose models are not in git: fetch them at build time (free, Google model storage).
RUN mkdir -p backend/models \
 && python - <<'EOF'
import urllib.request
base = "https://storage.googleapis.com/mediapipe-models/pose_landmarker/pose_landmarker_{v}/float16/latest/pose_landmarker_{v}.task"
for v in ("heavy", "full"):
    dst = f"backend/models/pose_landmarker_{v}.task"
    urllib.request.urlretrieve(base.format(v=v), dst)
    print("downloaded", dst)
EOF

# Application code, the skill, and the built frontend.
COPY backend/__init__.py backend/__init__.py
COPY backend/app backend/app
COPY skill skill
COPY --from=frontend /build/frontend/dist frontend/dist

# Code stays root-owned (read-only for the app); only the data dir is writable by uid 1000.
# (A recursive chown here would duplicate the ~40 MB model layer.)
RUN mkdir -p "$DATA_DIR" && chown user:user "$DATA_DIR"
USER user

EXPOSE 7860
HEALTHCHECK --interval=30s --timeout=5s --start-period=30s --retries=3 \
  CMD python -c "import os,urllib.request; urllib.request.urlopen(f'http://127.0.0.1:{os.environ.get(\"PORT\",\"7860\")}/api/health', timeout=4)" || exit 1

CMD ["sh", "-c", "exec uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-7860}"]
