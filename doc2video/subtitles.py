"""Caption chunking and SRT / WebVTT / ASS reading and writing."""

from __future__ import annotations

import re
from pathlib import Path
from typing import Any

from .languages import Language

LATIN_BREAK_AFTER = ".!?,;:"


SENTENCE_END_CJK = "。！？!?"
CLOSERS = "。、，！？!?」』）〕】"
BREAK_PREFERENCE = ("。！？!?", "、，；：」』）", "をにはがでとものへやし")


def _is_latin(text: str) -> bool:
    letters = [c for c in text if not c.isspace() and not c.isdigit()]
    return bool(letters) and sum(c.isascii() for c in letters) / len(letters) > 0.6


def _split_cjk(text: str, limit: int) -> list[str]:
    sentences = [m.group(0) for m in re.finditer(rf"[^{SENTENCE_END_CJK}]+[{SENTENCE_END_CJK}]*", text)]
    pieces: list[str] = []
    for sentence in sentences or [text]:
        rest = sentence.strip()
        while len(rest) > limit * 1.25:  # a slightly long sentence reads better whole
            cut = limit
            for chars in BREAK_PREFERENCE:
                positions = [i for i, c in enumerate(rest[:limit]) if c in chars and i >= limit * 0.4]
                if positions:
                    cut = positions[-1] + 1
                    break
            while cut < len(rest) and rest[cut] in CLOSERS:  # never start a caption with punctuation
                cut += 1
            pieces.append(rest[:cut])
            rest = rest[cut:].strip()
        if rest:
            pieces.append(rest)
    # Merge very short neighbours so captions do not flash by.
    merged: list[str] = []
    for piece in pieces:
        if merged and (len(piece) < limit * 0.3 or len(merged[-1]) < limit * 0.3) and len(merged[-1]) + len(piece) <= limit:
            merged[-1] += piece
        else:
            merged.append(piece)
    return [m.rstrip("、，") for m in merged]


def _split_latin(text: str, limit: int) -> list[str]:
    chunks: list[str] = []
    current: list[str] = []
    for word in text.split(" "):
        if current and len(" ".join(current + [word])) > limit:
            chunks.append(" ".join(current))
            current = []
        current.append(word)
        if word[-1:] in LATIN_BREAK_AFTER and len(" ".join(current)) >= limit * 0.5:
            chunks.append(" ".join(current))
            current = []
    if current:
        chunks.append(" ".join(current))
    return chunks


def split_captions(text: str, lang: Language) -> list[str]:
    """Split narration into caption-sized chunks, preferring sentence and clause boundaries."""
    text = re.sub(r"\s+", " ", text or "").strip()
    if not text:
        return []
    if lang.cjk and not _is_latin(text):
        return _split_cjk(text, lang.caption_max)
    return _split_latin(text, max(lang.caption_max, 42))


def time_captions(chunks: list[str], start: float, end: float, lang: Language) -> list[dict[str, Any]]:
    """Spread chunks over [start, end] in proportion to their spoken length."""
    weights = [max(1, lang.length(c)) + (2 if c[-1:] in "。！？.!?" else 0) for c in chunks]
    total = sum(weights) or 1
    out = []
    cursor = start
    for chunk, weight in zip(chunks, weights):
        span = (end - start) * weight / total
        out.append({"start": round(cursor, 3), "end": round(cursor + span, 3), "text": chunk})
        cursor += span
    return out


def srt_time(seconds: float) -> str:
    ms = max(0, round(seconds * 1000))
    h, rem = divmod(ms, 3_600_000)
    m, rem = divmod(rem, 60_000)
    s, ms = divmod(rem, 1000)
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def write_srt(captions: list[dict[str, Any]], path: Path, key: str = "text") -> Path:
    blocks = []
    for index, cap in enumerate((c for c in captions if str(c.get(key) or "").strip()), start=1):
        blocks.append(f"{index}\n{srt_time(cap['start'])} --> {srt_time(cap['end'])}\n{cap[key].strip()}\n")
    path.write_text("\n".join(blocks), encoding="utf-8")
    return path


def _ass_time(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    h, rem = divmod(cs, 360_000)
    m, rem = divmod(rem, 6000)
    s, cs = divmod(rem, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _ass_escape(text: str) -> str:
    return text.replace("\\", "\\\\").replace("{", "(").replace("}", ")").replace("\n", "\\N")


def write_bilingual_ass(captions: list[dict[str, Any]], path: Path, *, font: str = "Noto Sans CJK JP",
                        width: int = 1920, height: int = 1080) -> Path:
    """Target language large at the bottom, source language smaller above it."""
    scale = height / 1080
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Target,{font},{round(56 * scale)},&H00FFFFFF,&H00FFFFFF,&H00101010,&H64000000,1,0,0,0,100,100,0,0,1,{round(3 * scale)},1,2,80,80,{round(60 * scale)},1
Style: Source,{font},{round(34 * scale)},&H00E0E0E0,&H00E0E0E0,&H00101010,&H64000000,0,0,0,0,100,100,0,0,1,{round(2 * scale)},1,2,80,80,{round(140 * scale)},1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    for cap in captions:
        if cap.get("target"):
            lines.append(f"Dialogue: 0,{_ass_time(cap['start'])},{_ass_time(cap['end'])},Target,,0,0,0,,{_ass_escape(cap['target'])}")
        if cap.get("source"):
            lines.append(f"Dialogue: 0,{_ass_time(cap['start'])},{_ass_time(cap['end'])},Source,,0,0,0,,{_ass_escape(cap['source'])}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
    return path


TIME_RE = re.compile(r"(\d+):(\d{2}):(\d{2})[,.](\d{1,3})|(\d{2}):(\d{2})[,.](\d{1,3})")
SPEAKER_RE = re.compile(r"^\s*(?:\[([^\]]{1,40})\]|([A-Za-z][\w .'-]{0,30}))\s*:\s+(.+)$", re.S)


def _parse_time(value: str) -> float:
    match = TIME_RE.search(value)
    if not match:
        raise ValueError(f"bad timestamp: {value!r}")
    if match.group(1) is not None:
        h, m, s, ms = match.group(1, 2, 3, 4)
    else:
        h, (m, s, ms) = "0", match.group(5, 6, 7)
    return int(h) * 3600 + int(m) * 60 + int(s) + int(ms.ljust(3, "0")) / 1000


def parse_subtitles(text: str) -> list[dict[str, Any]]:
    """Read SRT or WebVTT. A leading "Name: " on a cue becomes the speaker."""
    segments: list[dict[str, Any]] = []
    for block in re.split(r"\n\s*\n", text.replace("\r\n", "\n").strip()):
        lines = [line for line in block.split("\n") if line.strip()]
        timing = next((i for i, line in enumerate(lines) if "-->" in line), None)
        if timing is None:
            continue
        start_raw, end_raw = lines[timing].split("-->", 1)
        body = " ".join(lines[timing + 1 :]).strip()
        body = re.sub(r"<[^>]+>", "", body)
        if not body:
            continue
        speaker = "A"
        match = SPEAKER_RE.match(body)
        if match:
            speaker = (match.group(1) or match.group(2)).strip()
            body = match.group(3).strip()
        segments.append({"start": _parse_time(start_raw), "end": _parse_time(end_raw.strip().split(" ")[0]),
                         "text": body, "speaker": speaker})
    return segments
