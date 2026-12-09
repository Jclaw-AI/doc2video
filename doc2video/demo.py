"""Generate public sample inputs so the whole pipeline can be tried without your own files."""

from __future__ import annotations

from pathlib import Path

from .media import ffmpeg

SAMPLE_DIR = Path(__file__).resolve().parent / "samples"

INTERVIEW_SRT = """1
00:00:00,500 --> 00:00:04,800
Host: Thanks for joining us. What changed for small teams this year?

2
00:00:05,200 --> 00:00:10,500
Guest: The biggest change is that one developer can now ship what used to take a whole team.

3
00:00:11,000 --> 00:00:15,500
Guest: But you still need good tests, because the model will happily write bugs too.

4
00:00:16,000 --> 00:00:19,500
Host: So the advice is to automate, and to keep checking.
"""


def sample_document() -> Path:
    return SAMPLE_DIR / "sample_ja.md"


def make_sample_interview(out_dir: Path) -> tuple[Path, Path]:
    """A 20-second test-pattern video with an English-ish tone track, plus its English transcript."""
    out_dir.mkdir(parents=True, exist_ok=True)
    video = out_dir / "sample_interview.mp4"
    ffmpeg("-f", "lavfi", "-i", "testsrc2=size=1280x720:rate=30:duration=20",
           "-f", "lavfi", "-i", "sine=frequency=330:sample_rate=48000:duration=20",
           "-af", "volume=0.15", "-c:v", "libx264", "-preset", "veryfast", "-pix_fmt", "yuv420p",
           "-c:a", "aac", "-shortest", str(video))
    transcript = out_dir / "sample_interview.en.srt"
    transcript.write_text(INTERVIEW_SRT, encoding="utf-8")
    return video, transcript
