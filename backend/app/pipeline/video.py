"""Video probing and normalisation (ffmpeg from imageio-ffmpeg, no system install)."""
from __future__ import annotations

import subprocess
from dataclasses import dataclass
from pathlib import Path

import cv2
import imageio_ffmpeg

MAX_DIM = 1280  # longest side after normalisation
TARGET_FPS = 30


class PipelineError(Exception):
    """An error with a message that is safe and useful to show the user."""

    def __init__(self, user_message: str, detail: str = ""):
        super().__init__(user_message)
        self.user_message = user_message
        self.detail = detail


@dataclass
class VideoInfo:
    frames: int
    fps: float
    width: int
    height: int

    @property
    def duration_s(self) -> float:
        return self.frames / self.fps if self.fps else 0.0


def probe(path: Path) -> VideoInfo:
    cap = cv2.VideoCapture(str(path))
    if not cap.isOpened():
        raise PipelineError("We couldn't open this file as a video. Please upload an MP4, MOV or WebM file.")
    info = VideoInfo(
        frames=int(cap.get(cv2.CAP_PROP_FRAME_COUNT)),
        fps=float(cap.get(cv2.CAP_PROP_FPS) or 0),
        width=int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)),
        height=int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT)),
    )
    cap.release()
    return info


def normalise(src: Path, dst: Path, max_s: float = 61.0, timeout_s: int = 300) -> VideoInfo:
    """Re-encode to browser-friendly H.264, constant 30 fps, longest side <= 1280, no audio.

    ffmpeg applies the phone's rotation metadata by default, so the output is upright.
    """
    vf = (
        f"scale='min({MAX_DIM},iw)':'min({MAX_DIM},ih)':force_original_aspect_ratio=decrease,"
        "scale=trunc(iw/2)*2:trunc(ih/2)*2,"
        f"fps={TARGET_FPS}"
    )
    cmd = [
        # -protocol_whitelist file: a crafted playlist can't make ffmpeg fetch URLs (security review L1).
        # -t: a file whose header lies about its length can't make us transcode hours of video (H1).
        imageio_ffmpeg.get_ffmpeg_exe(), "-y", "-loglevel", "error", "-protocol_whitelist", "file",
        "-i", str(src), "-t", str(max_s),
        "-vf", vf, "-c:v", "libx264", "-preset", "veryfast", "-crf", "23",
        "-pix_fmt", "yuv420p", "-an", "-movflags", "+faststart", str(dst),
    ]
    try:
        proc = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout_s)
    except subprocess.TimeoutExpired:
        dst.unlink(missing_ok=True)
        raise PipelineError("This video took too long to prepare. Please trim it to 60 s or less.")
    if proc.returncode != 0 or not dst.exists():
        raise PipelineError(
            "We couldn't read this video. Try exporting it again as MP4 (H.264).",
            detail=proc.stderr[-2000:],
        )
    return probe(dst)
