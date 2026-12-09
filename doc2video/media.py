"""Thin wrappers around ffmpeg / ffprobe."""

from __future__ import annotations

import functools
import shutil
import subprocess
from pathlib import Path

SAMPLE_RATE = 48000


class MediaError(RuntimeError):
    pass


def require_ffmpeg() -> None:
    for tool in ("ffmpeg", "ffprobe"):
        if not shutil.which(tool):
            raise MediaError(f"{tool} not found. Install FFmpeg (macOS: brew install ffmpeg, Ubuntu: apt install ffmpeg).")


def run(cmd: list[str], *, cwd: Path | None = None, timeout: int = 3600) -> subprocess.CompletedProcess[str]:
    result = subprocess.run(cmd, cwd=cwd, capture_output=True, text=True, timeout=timeout)
    if result.returncode != 0:
        tail = (result.stderr or result.stdout or "").strip()[-1200:]
        raise MediaError(f"{cmd[0]} failed ({result.returncode}): {tail}")
    return result


def ffmpeg(*args: str, cwd: Path | None = None, timeout: int = 3600) -> None:
    run(["ffmpeg", "-y", "-hide_banner", "-loglevel", "error", *args], cwd=cwd, timeout=timeout)


def probe_duration(path: Path) -> float:
    result = run(["ffprobe", "-v", "error", "-show_entries", "format=duration",
                  "-of", "default=noprint_wrappers=1:nokey=1", str(path)], timeout=120)
    try:
        return float(result.stdout.strip())
    except ValueError as exc:
        raise MediaError(f"could not read duration of {path.name}") from exc


def has_audio(path: Path) -> bool:
    result = run(["ffprobe", "-v", "error", "-select_streams", "a", "-show_entries", "stream=index",
                  "-of", "csv=p=0", str(path)], timeout=120)
    return bool(result.stdout.strip())


def has_video(path: Path) -> bool:
    result = run(["ffprobe", "-v", "error", "-select_streams", "v", "-show_entries", "stream=codec_name",
                  "-of", "csv=p=0", str(path)], timeout=120)
    # Cover art in audio files shows up as an mjpeg/png "video" stream.
    codecs = [c for c in result.stdout.split() if c not in {"mjpeg", "png"}]
    return bool(codecs)


@functools.lru_cache(maxsize=None)
def has_filter(name: str) -> bool:
    """True if this ffmpeg build has the named filter (e.g. "subtitles" needs libass)."""
    try:
        result = run(["ffmpeg", "-hide_banner", "-filters"], timeout=60)
    except (MediaError, FileNotFoundError):
        return False
    return any(line.split()[1:2] == [name] for line in result.stdout.splitlines())


def atempo_chain(speed: float) -> list[str]:
    """ffmpeg's atempo accepts 0.5-2.0 per instance; chain instances for larger factors."""
    filters: list[str] = []
    remaining = max(0.25, speed)
    while remaining > 2.0:
        filters.append("atempo=2.0")
        remaining /= 2.0
    while remaining < 0.5:
        filters.append("atempo=0.5")
        remaining /= 0.5
    filters.append(f"atempo={remaining:.4f}")
    return filters


def to_wav(src: Path, dst: Path, *, extra_filters: list[str] | None = None, trim_silence: bool = False) -> Path:
    """Convert any audio to 48 kHz stereo 16-bit WAV, optionally trimming leading/trailing silence."""
    filters: list[str] = []
    if trim_silence:
        filters.append("silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.02")
        filters += ["areverse", "silenceremove=start_periods=1:start_threshold=-45dB:start_silence=0.05", "areverse"]
    filters += extra_filters or []
    filters.append(f"aresample={SAMPLE_RATE}")
    args = ["-i", str(src)]
    if filters:
        args += ["-af", ",".join(filters)]
    ffmpeg(*args, "-ac", "2", "-c:a", "pcm_s16le", str(dst))
    return dst


def silence(dst: Path, seconds: float) -> Path:
    ffmpeg("-f", "lavfi", "-i", f"anullsrc=r={SAMPLE_RATE}:cl=stereo", "-t", f"{max(0.01, seconds):.3f}",
           "-c:a", "pcm_s16le", str(dst))
    return dst


def concat_wavs(parts: list[Path], dst: Path) -> Path:
    """Concatenate WAV files that share one format (as produced by to_wav / silence)."""
    listing = dst.with_suffix(".txt")
    listing.write_text("".join(f"file '{p.resolve().as_posix()}'\n" for p in parts), encoding="utf-8")
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-c:a", "pcm_s16le", str(dst))
    listing.unlink(missing_ok=True)
    return dst
