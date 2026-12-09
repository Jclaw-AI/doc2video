"""Speech-to-text through an OpenAI-compatible /audio/transcriptions endpoint."""

from __future__ import annotations

import json
import re
from pathlib import Path
from typing import Any

import requests

from .config import Settings
from .media import ffmpeg, probe_duration
from .subtitles import parse_subtitles

CHUNK_SECONDS = 600  # 10 min of 16 kHz mono MP3 stays far below the common 25 MB upload limit


class STTError(RuntimeError):
    pass


def load_transcript(path: Path) -> list[dict[str, Any]]:
    """Read an existing transcript: .srt, .vtt, or JSON (list of {start, end, text[, speaker]})."""
    text = path.read_text(encoding="utf-8-sig")
    if path.suffix.lower() == ".json":
        data = json.loads(text)
        items = data.get("segments", data) if isinstance(data, dict) else data
        segments = [{"start": float(i["start"]), "end": float(i["end"]), "text": str(i["text"]).strip(),
                     "speaker": str(i.get("speaker") or "A")} for i in items if str(i.get("text") or "").strip()]
    else:
        segments = parse_subtitles(text)
    if not segments:
        raise STTError(f"no segments found in {path.name}")
    return segments


def _chunks(media: Path, work_dir: Path) -> list[Path]:
    work_dir.mkdir(parents=True, exist_ok=True)
    ffmpeg("-i", str(media), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "libmp3lame", "-b:a", "48k",
           "-f", "segment", "-segment_time", str(CHUNK_SECONDS), str(work_dir / "chunk_%03d.mp3"))
    return sorted(work_dir.glob("chunk_*.mp3"))


def _openai_transcribe(media: Path, work_dir: Path, settings: Settings, language: str) -> list[dict[str, Any]]:
    base, key = settings.stt_endpoint()
    if not key:
        raise STTError("OPENAI_API_KEY (or DOC2VIDEO_STT_API_KEY) is not set; pass --transcript or use --mock")
    segments: list[dict[str, Any]] = []
    offset = 0.0
    for chunk in _chunks(media, work_dir / "stt_chunks"):
        cache = chunk.with_suffix(".json")
        if cache.exists():
            payload = json.loads(cache.read_text(encoding="utf-8"))
        else:
            with chunk.open("rb") as audio:
                response = requests.post(
                    base + "/audio/transcriptions",
                    headers={"Authorization": f"Bearer {key}"},
                    data={"model": settings.stt_model, "language": language.split("-")[0],
                          "response_format": "verbose_json", "timestamp_granularities[]": "segment"},
                    files={"file": (chunk.name, audio, "audio/mpeg")},
                    timeout=900,
                )
            if not response.ok:
                raise STTError(f"transcription failed (HTTP {response.status_code}): {response.text.strip()[:300]}")
            payload = response.json()
            cache.write_text(json.dumps(payload, ensure_ascii=False), encoding="utf-8")
        items = payload.get("segments") or []
        if not items and payload.get("text"):  # models without segment timestamps
            items = [{"start": 0, "end": probe_duration(chunk), "text": payload["text"]}]
        for item in items:
            text = str(item.get("text") or "").strip()
            if text:
                segments.append({"start": round(offset + float(item.get("start") or 0), 3),
                                 "end": round(offset + float(item.get("end") or 0), 3),
                                 "text": text, "speaker": str(item.get("speaker") or "A")})
        offset += probe_duration(chunk)
    return segments


def _mock_transcribe(media: Path) -> list[dict[str, Any]]:
    duration = probe_duration(media)
    segments, start, index = [], 0.5, 1
    while start + 2 < duration:
        end = min(duration - 0.2, start + 5.5)
        segments.append({"start": round(start, 3), "end": round(end, 3),
                         "text": f"This is placeholder sentence number {index} from the mock transcriber.",
                         "speaker": "A"})
        start, index = end + 0.5, index + 1
    return segments


def transcribe(media: Path, work_dir: Path, settings: Settings) -> list[dict[str, Any]]:
    if settings.stt_provider == "mock":
        segments = _mock_transcribe(media)
    elif settings.stt_provider == "openai":
        segments = _openai_transcribe(media, work_dir, settings, settings.source_lang)
    else:
        raise STTError(f"unknown STT provider: {settings.stt_provider} (openai, mock)")
    if not segments:
        raise STTError("the transcript is empty; does the file contain clear speech?")
    return segments


def coalesce(segments: list[dict[str, Any]], *, max_seconds: float = 14.0, max_chars: int = 240) -> list[dict[str, Any]]:
    """Join fragments of one sentence by the same speaker, so translation sees whole sentences."""
    merged: list[dict[str, Any]] = []
    for item in segments:
        if merged:
            prev = merged[-1]
            open_sentence = not re.search(r"[.!?。！？][\"')\]]?$", prev["text"].strip())
            text = f"{prev['text']} {item['text']}".strip()
            if (open_sentence and prev["speaker"] == item["speaker"]
                    and item["end"] - prev["start"] <= max_seconds and len(text) <= max_chars):
                prev["text"], prev["end"] = text, item["end"]
                continue
        merged.append(dict(item))
    for index, item in enumerate(merged):
        item["id"] = index
    return merged
