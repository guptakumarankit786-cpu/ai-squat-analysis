"""Upload the app to a Hugging Face Docker Space.

    python -m backend.scripts.deploy_space <username>/<space-name>

Uploads ONLY what the app needs to build and run, taken from the last git commit (so nothing
uncommitted or git-ignored can leak): Dockerfile, .dockerignore, backend app + requirements,
frontend source, the skill. Build logs, AI-usage notes, chat notes, tests, samples and data stay
private on GitHub. Auth: run `hf auth login` yourself first (write token); this script never
handles the token.
"""
from __future__ import annotations

import subprocess
import sys
import tarfile
import tempfile
from io import BytesIO
from pathlib import Path

from huggingface_hub import HfApi

ROOT = Path(__file__).resolve().parents[2]
INCLUDE = [
    "Dockerfile", ".dockerignore",
    "backend/__init__.py", "backend/app", "backend/requirements.txt",
    "frontend", "skill",
]
EXCLUDE_PARTS = ("node_modules", "dist", "public/demo/video.mp4")

SPACE_README = """---
title: Squat Check
colorFrom: blue
colorTo: green
sdk: docker
app_port: 7860
pinned: false
short_description: Per-rep barbell squat feedback from a side-view video
---

# Squat Check

Upload a side-view barbell squat video and get per-rep feedback: joints, bar path and midfoot drawn on
the video, and every finding checked against a 35-page coaching document with the page cited. When
the video can't show something, the app says "can't be judged" instead of guessing.

- **Rules:** the coaching standard is a data file (`skill/squat-standard/criteria.json` + `SKILL.md`);
  open the **Rules** tab in the app to see every threshold and page.
- **Cost:** $0. A free rule engine applies the skill; pose estimation runs on CPU (MediaPipe).
- **Privacy:** uploads and results are deleted after 24 hours.
- **Speed:** analysis takes several times the video's length on the free CPU. Keep clips short (≤ 60 s).
"""


def main(repo_id: str, dry_run: bool = False) -> None:
    raw = subprocess.run(["git", "archive", "--format=tar", "HEAD", *INCLUDE], cwd=ROOT,
                         capture_output=True, check=True).stdout
    with tempfile.TemporaryDirectory() as tmp:
        out = Path(tmp)
        with tarfile.open(fileobj=BytesIO(raw)) as tar:
            members = [m for m in tar.getmembers() if not any(p in m.name for p in EXCLUDE_PARTS)]
            tar.extractall(out, members=members, filter="data")
        (out / "README.md").write_text(SPACE_README, encoding="utf-8")
        files = sorted(p.relative_to(out).as_posix() for p in out.rglob("*") if p.is_file())
        print(f"Uploading {len(files)} files to spaces/{repo_id}:")
        for f in files:
            print("  ", f)
        if dry_run:
            print("Dry run: nothing uploaded.")
            return
        HfApi().upload_folder(repo_id=repo_id, repo_type="space", folder_path=out,
                              commit_message="Deploy Squat Check")
    print(f"Done. Build logs: https://huggingface.co/spaces/{repo_id}?logs=build")
    print(f"App: https://{repo_id.replace('/', '-').replace('_', '-').lower()}.hf.space")


if __name__ == "__main__":
    args = [a for a in sys.argv[1:] if a != "--dry-run"]
    if len(args) != 1 or "/" not in args[0]:
        sys.exit("usage: python -m backend.scripts.deploy_space <username>/<space-name> [--dry-run]")
    main(args[0], dry_run="--dry-run" in sys.argv)
