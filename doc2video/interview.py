"""Dub an interview or talk: transcribe, translate, re-voice, mix and subtitle."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .config import Settings
from .languages import Language, get_language
from .llm import LLMError, chat_json
from .media import (MediaError, atempo_chain, concat_wavs, ffmpeg, has_audio, has_filter, has_video, probe_duration,
                    require_ffmpeg, silence, to_wav)
from .stt import coalesce, load_transcript, transcribe
from .subtitles import split_captions, time_captions, write_bilingual_ass, write_srt
from .tts import synthesize, voice_for

Progress = Callable[[int, str], None]
BATCH = 30
ISO639_2 = {"ja": "jpn", "en": "eng", "zh": "chi", "ko": "kor", "fr": "fre", "de": "ger", "es": "spa"}

TRANSLATE_PROMPT = """You translate {src} interview transcripts into natural spoken {dst} for dubbing.
Keep names, organisations, numbers and technical terms exact. Do not add facts. Keep each line about
as long to speak as the original, so it fits the same time slot. Use a natural conversational register.
Return only JSON: {{"items": [{{"id": <id>, "text": "<translation>"}}]}} with one item per input id."""

SHORTEN_PROMPT = """You are a dubbing editor. Rewrite the {dst} line so it can be spoken in about
{seconds:.1f} seconds (roughly {units} {unit_name}), keeping its meaning and all key facts.
Return only JSON: {{"text": "<shorter line>"}}"""


class InterviewError(RuntimeError):
    pass


def _iso(lang: Language) -> str:
    return ISO639_2.get(lang.code.split("-")[0], "und")


def translate_segments(segments: list[dict[str, Any]], settings: Settings, progress: Progress) -> None:
    src, dst = get_language(settings.source_lang), get_language(settings.target_lang)
    for start in range(0, len(segments), BATCH):
        batch = segments[start : start + BATCH]
        progress(30 + int(20 * start / len(segments)), f"translating {start + 1}-{start + len(batch)}")
        try:
            result = chat_json(
                settings, TRANSLATE_PROMPT.format(src=src.name, dst=dst.name),
                json.dumps({"items": [{"id": s["id"], "text": s["text"],
                                       "seconds": round(s["end"] - s["start"], 1)} for s in batch]},
                           ensure_ascii=False),
                temperature=0.2,
            )
            translated = {int(i["id"]): str(i["text"]).strip() for i in result.get("items") or []
                          if isinstance(i, dict) and str(i.get("text") or "").strip()}
        except LLMError as exc:
            if settings.llm_provider != "mock":
                raise InterviewError(f"translation failed: {exc}") from exc
            translated = {}
        for seg in batch:
            seg["translation"] = translated.get(seg["id"]) or f"[{dst.code}] {seg['text']}"


def shorten_line(text: str, seconds: float, settings: Settings, lang: Language) -> str:
    units = max(2, round(seconds * lang.rate))
    try:
        result = chat_json(settings, SHORTEN_PROMPT.format(dst=lang.name, seconds=seconds, units=units,
                                                           unit_name="characters" if lang.cjk else "words"),
                           text, temperature=0.2, max_tokens=1000, timeout=120)
    except LLMError:
        return text
    return str(result.get("text") or text).strip()


def build_dub_track(segments: list[dict[str, Any]], total: float, work: Path, settings: Settings,
                    progress: Progress) -> Path:
    """Voice every segment and place it at its original start time, compressing time only when needed."""
    lang = get_language(settings.target_lang)
    speakers: dict[str, int] = {}
    parts: list[Path] = []
    cursor = 0.0
    for index, seg in enumerate(segments):
        progress(50 + int(35 * index / len(segments)), f"dubbing {index + 1}/{len(segments)}")
        voice = voice_for(settings, speakers.setdefault(seg.get("speaker", "A"), len(speakers)))
        start = max(cursor, seg["start"])
        next_start = segments[index + 1]["start"] if index + 1 < len(segments) else total
        available = max(0.3, next_start - start)
        raw = synthesize(seg["translation"], work / f"seg_{index:04d}.wav", settings, voice=voice)
        length = probe_duration(raw)
        if length / available > settings.max_dub_speed and settings.llm_provider != "mock":
            shorter = shorten_line(seg["translation"], available * 0.95, settings, lang)
            if shorter and shorter != seg["translation"]:
                seg["translation"] = shorter
                raw = synthesize(shorter, raw, settings, voice=voice)
                length = probe_duration(raw)
        speed = max(1.0, length / available)
        fitted = work / f"fit_{index:04d}.wav"
        filters = (atempo_chain(speed) if speed > 1.01 else []) + [f"atrim=duration={available:.3f}"]
        to_wav(raw, fitted, extra_filters=filters)
        spoken = min(available, length / speed)
        if start - cursor > 0.01:
            parts.append(silence(work / f"gap_{index:04d}.wav", start - cursor))
        parts.append(fitted)
        seg.update({"dub_start": round(start, 3), "dub_end": round(start + spoken, 3), "speed": round(speed, 3),
                    "voice": voice})
        cursor = start + spoken
    if total - cursor > 0.01:
        parts.append(silence(work / "tail.wav", total - cursor))
    return concat_wavs(parts, work / "dub.wav")


def write_subtitles(segments: list[dict[str, Any]], out_dir: Path, settings: Settings) -> dict[str, Path]:
    src, dst = get_language(settings.source_lang), get_language(settings.target_lang)
    target_caps: list[dict[str, Any]] = []
    for seg in segments:
        chunks = split_captions(seg["translation"], dst)
        target_caps += time_captions(chunks, seg["dub_start"], max(seg["dub_end"], seg["dub_start"] + 0.8), dst)
    files = {
        "target_srt": write_srt(target_caps, out_dir / f"subtitles.{dst.code}.srt"),
        "source_srt": write_srt([{"start": s["start"], "end": s["end"], "text": s["text"]} for s in segments],
                                out_dir / f"subtitles.{src.code}.srt"),
    }
    bilingual = [{"start": min(s["start"], s["dub_start"]), "end": max(s["end"], s["dub_end"]),
                  "target": s["translation"], "source": s["text"]} for s in segments]
    files["bilingual_ass"] = write_bilingual_ass(bilingual, out_dir / "subtitles.bilingual.ass",
                                                 width=settings.width, height=settings.height)
    return files


def process_interview(media: Path, out_dir: Path, settings: Settings, *, transcript: Path | None = None,
                      keep_original: bool = True, burn: bool = False,
                      progress: Progress = lambda p, m: None) -> dict[str, Any]:
    require_ffmpeg()
    media = media.resolve()
    if not media.is_file():
        raise InterviewError(f"file not found: {media}")
    out_dir.mkdir(parents=True, exist_ok=True)
    work = out_dir / "work"
    work.mkdir(exist_ok=True)
    total = probe_duration(media)
    video_in = has_video(media)

    progress(5, "transcribing")
    raw_segments = load_transcript(transcript) if transcript else transcribe(media, work, settings)
    segments = coalesce(sorted(raw_segments, key=lambda s: s["start"]))
    translate_segments(segments, settings, progress)
    dub = build_dub_track(segments, total, work, settings, progress)
    subs = write_subtitles(segments, out_dir, settings)
    (out_dir / "segments.json").write_text(json.dumps(segments, ensure_ascii=False, indent=2), encoding="utf-8")

    progress(88, "mixing")
    original_audio = keep_original and has_audio(media)
    if original_audio:
        audio_graph = ("[0:a:0]aresample=48000,volume=0.9[orig];[1:a:0]aresample=48000,asplit=2[dub][key];"
                       "[orig][key]sidechaincompress=threshold=0.02:ratio=10:attack=80:release=400[ducked];"
                       "[ducked][dub]amix=inputs=2:duration=first:normalize=0,loudnorm=I=-16:TP=-1.5:LRA=11[a]")
    else:
        audio_graph = "[1:a:0]loudnorm=I=-16:TP=-1.5:LRA=11[a]"
    dst, src = get_language(settings.target_lang), get_language(settings.source_lang)
    result: dict[str, Any] = {"segments": len(segments), "duration_sec": round(total, 2),
                              "subtitles": {k: str(v) for k, v in subs.items()}}
    if not video_in:
        audio_out = out_dir / f"dubbed.{dst.code}.m4a"
        ffmpeg("-i", str(media), "-i", str(dub), "-filter_complex", audio_graph, "-map", "[a]",
               "-c:a", "aac", "-b:a", "192k", str(audio_out))
        result["audio"] = str(audio_out)
        progress(100, "done")
        return result

    video_out = out_dir / f"dubbed.{dst.code}.mp4"
    burned = burn and has_filter("subtitles")
    if burned:
        graph = audio_graph + f";[0:v:0]subtitles={subs['bilingual_ass'].name}[v]"
        ffmpeg("-i", str(media), "-i", str(dub), "-filter_complex", graph, "-map", "[v]", "-map", "[a]",
               "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-c:a", "aac", "-b:a", "192k",
               "-movflags", "+faststart", str(video_out), cwd=out_dir)
    else:
        # Soft subtitles: selectable in players. Copy the video stream when the codec fits in MP4.
        lang_tags = ["-metadata:s:a:0", f"language={_iso(dst)}", "-metadata:s:s:0", f"language={_iso(dst)}",
                     "-metadata:s:s:1", f"language={_iso(src)}", "-disposition:s:0", "default"]
        inputs = ["-i", str(media), "-i", str(dub), "-i", str(subs["target_srt"]), "-i", str(subs["source_srt"]),
                  "-filter_complex", audio_graph, "-map", "0:v:0", "-map", "[a]", "-map", "2:s", "-map", "3:s"]
        tail = ["-c:a", "aac", "-b:a", "192k", "-c:s", "mov_text", *lang_tags, "-movflags", "+faststart", str(video_out)]
        try:
            ffmpeg(*inputs, "-c:v", "copy", *tail)
        except MediaError:
            ffmpeg(*inputs, "-c:v", "libx264", "-preset", "veryfast", "-crf", "20", "-pix_fmt", "yuv420p", *tail)
    result.update({"video": str(video_out), "burned_subtitles": burned})
    if burn and not burned:
        result["note"] = "ffmpeg has no 'subtitles' filter (libass); subtitles were added as selectable tracks."
    progress(100, "done")
    return result
