"""Load the document-derived skill at analysis time (never cached across runs, so edits apply immediately)."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path

SKILL_DIR = Path(__file__).resolve().parents[2] / "skill" / "squat-standard"


def load_skill(skill_dir: Path = SKILL_DIR) -> dict:
    raw = (skill_dir / "criteria.json").read_bytes()
    data = json.loads(raw)
    data["_sha256"] = hashlib.sha256(raw).hexdigest()[:12]
    data["_skill_md"] = (skill_dir / "SKILL.md").read_text(encoding="utf-8")
    return data
