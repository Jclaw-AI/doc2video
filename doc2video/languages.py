"""Per-language settings: how fast people speak, how captions are split."""

from __future__ import annotations

import re
from dataclasses import dataclass


@dataclass(frozen=True)
class Language:
    code: str
    name: str  # name used in LLM prompts
    # Characters per second for CJK languages, words per second otherwise.
    rate: float
    caption_max: int  # max characters per caption line
    cjk: bool

    def speech_seconds(self, text: str) -> float:
        text = (text or "").strip()
        if not text:
            return 0.0
        pauses = len(re.findall(r"[。！？!?.]", text)) * 0.35
        return max(1.0, self.length(text) / self.rate + pauses)

    def length(self, text: str) -> int:
        return len(re.sub(r"\s+", "", text)) if self.cjk else len(text.split())


LANGUAGES: dict[str, Language] = {
    "ja": Language("ja", "Japanese", 7.5, 26, True),
    "en": Language("en", "English", 2.6, 42, False),
    "zh-Hans": Language("zh-Hans", "Simplified Chinese", 4.5, 22, True),
    "zh-Hant": Language("zh-Hant", "Traditional Chinese", 4.5, 22, True),
    "ko": Language("ko", "Korean", 6.5, 26, True),
}

ALIASES = {"jp": "ja", "zh": "zh-Hans", "zh-cn": "zh-Hans", "zh-tw": "zh-Hant", "kr": "ko"}


def get_language(code: str | None) -> Language:
    """Return a known language profile, or a generic word-based one for anything else."""
    code = (code or "ja").strip()
    code = ALIASES.get(code.lower(), code)
    if code in LANGUAGES:
        return LANGUAGES[code]
    return Language(code, code, 2.6, 42, False)


def split_sentences(text: str) -> list[str]:
    """Split on CJK and Latin sentence endings; every line break is also a boundary."""
    out: list[str] = []
    for line in (text or "").splitlines():
        line = line.strip()
        if not line:
            continue
        for part in re.split(r"(?<=[。！？!?])|(?<=\.)\s+", line):
            part = part.strip()
            if part:
                out.append(part)
    return out
