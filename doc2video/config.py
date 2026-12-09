"""Settings, read from environment variables (and an optional .env file).

Every external service is reached through an OpenAI- or Anthropic-compatible
base URL, so any compatible provider works. APIRouter is the suggested default.
"""

from __future__ import annotations

import os
from dataclasses import dataclass, field, replace
from pathlib import Path

DEFAULT_OPENAI_BASE_URL = "https://apirouter.jp/v1"
DEFAULT_ANTHROPIC_BASE_URL = "https://apirouter.jp"


def load_dotenv(path: Path) -> None:
    """Minimal .env loader: KEY=VALUE lines; variables already in the environment win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip().removeprefix("export ").strip()
        value = value.strip().strip('"').strip("'")
        os.environ.setdefault(key, value)


def _env(name: str, default: str = "") -> str:
    return os.environ.get(name, default).strip() or default


def _float(name: str, default: float) -> float:
    try:
        return float(_env(name) or default)
    except ValueError:
        return default


@dataclass
class Settings:
    # Language of narration / dubbing / subtitles, and the language of interview audio.
    target_lang: str = "ja"
    source_lang: str = "en"

    # LLM: "openai" (OpenAI-compatible /chat/completions), "anthropic" (/v1/messages) or "mock".
    llm_provider: str = "openai"
    llm_model: str = "gpt-4.1-mini"
    openai_base_url: str = DEFAULT_OPENAI_BASE_URL
    openai_api_key: str = ""
    anthropic_base_url: str = DEFAULT_ANTHROPIC_BASE_URL
    anthropic_api_key: str = ""

    # Text-to-speech: "openai" (/audio/speech), "say" (macOS built-in voices) or "mock".
    tts_provider: str = "openai"
    tts_base_url: str = ""
    tts_api_key: str = ""
    tts_model: str = "gpt-4o-mini-tts"
    tts_voices: list[str] = field(default_factory=lambda: ["alloy"])
    tts_instructions: str = ""
    tts_speed: float = 1.0

    # Speech-to-text for interviews: "openai" (/audio/transcriptions) or "mock".
    stt_provider: str = "openai"
    stt_base_url: str = ""
    stt_api_key: str = ""
    stt_model: str = "whisper-1"

    # Rendering
    width: int = 1920
    height: int = 1080
    fps: int = 30
    font: str = ""
    max_dub_speed: float = 1.35

    def tts_endpoint(self) -> tuple[str, str]:
        return (self.tts_base_url or self.openai_base_url).rstrip("/"), self.tts_api_key or self.openai_api_key

    def stt_endpoint(self) -> tuple[str, str]:
        return (self.stt_base_url or self.openai_base_url).rstrip("/"), self.stt_api_key or self.openai_api_key

    def with_mock(self) -> "Settings":
        """Offline mode: no network calls, placeholder text and synthetic audio."""
        return replace(self, llm_provider="mock", tts_provider="mock", stt_provider="mock")

    @classmethod
    def from_env(cls, env_file: Path | None = None) -> "Settings":
        load_dotenv(env_file or Path.cwd() / ".env")
        llm_provider = _env("DOC2VIDEO_LLM_PROVIDER", "openai").lower()
        default_model = "claude-sonnet-5-5" if llm_provider == "anthropic" else "gpt-4.1-mini"
        voices = [v.strip() for v in _env("DOC2VIDEO_TTS_VOICES", "alloy").split(",") if v.strip()]
        settings = cls(
            target_lang=_env("DOC2VIDEO_TARGET_LANG", "ja"),
            source_lang=_env("DOC2VIDEO_SOURCE_LANG", "en"),
            llm_provider=llm_provider,
            llm_model=_env("DOC2VIDEO_LLM_MODEL", default_model),
            openai_base_url=_env("OPENAI_BASE_URL", DEFAULT_OPENAI_BASE_URL),
            openai_api_key=_env("OPENAI_API_KEY"),
            anthropic_base_url=_env("ANTHROPIC_BASE_URL", DEFAULT_ANTHROPIC_BASE_URL),
            anthropic_api_key=_env("ANTHROPIC_API_KEY"),
            tts_provider=_env("DOC2VIDEO_TTS_PROVIDER", "openai").lower(),
            tts_base_url=_env("DOC2VIDEO_TTS_BASE_URL"),
            tts_api_key=_env("DOC2VIDEO_TTS_API_KEY"),
            tts_model=_env("DOC2VIDEO_TTS_MODEL", "gpt-4o-mini-tts"),
            tts_voices=voices or ["alloy"],
            tts_instructions=_env("DOC2VIDEO_TTS_INSTRUCTIONS"),
            tts_speed=_float("DOC2VIDEO_TTS_SPEED", 1.0),
            stt_provider=_env("DOC2VIDEO_STT_PROVIDER", "openai").lower(),
            stt_base_url=_env("DOC2VIDEO_STT_BASE_URL"),
            stt_api_key=_env("DOC2VIDEO_STT_API_KEY"),
            stt_model=_env("DOC2VIDEO_STT_MODEL", "whisper-1"),
            width=int(_float("DOC2VIDEO_WIDTH", 1920)),
            height=int(_float("DOC2VIDEO_HEIGHT", 1080)),
            fps=int(_float("DOC2VIDEO_FPS", 30)),
            font=_env("DOC2VIDEO_FONT"),
            max_dub_speed=_float("DOC2VIDEO_MAX_DUB_SPEED", 1.35),
        )
        if _env("DOC2VIDEO_MOCK").lower() in {"1", "true", "yes"}:
            settings = settings.with_mock()
        return settings
