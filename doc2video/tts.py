"""Text-to-speech: OpenAI-compatible /audio/speech, macOS `say`, or a synthetic mock voice."""

from __future__ import annotations

import shutil
import subprocess
from pathlib import Path

import requests

from .config import Settings
from .languages import get_language
from .media import SAMPLE_RATE, MediaError, ffmpeg, to_wav

# Default `say` voices when the configured voice is an OpenAI voice name.
SAY_VOICES = {"ja": "Kyoko", "en": "Samantha", "zh-Hans": "Tingting", "zh-Hant": "Meijia", "ko": "Yuna"}
OPENAI_VOICES = {"alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer", "verse"}


class TTSError(RuntimeError):
    pass


def voice_for(settings: Settings, speaker_index: int = 0) -> str:
    voices = settings.tts_voices or ["alloy"]
    return voices[speaker_index % len(voices)]


def _openai_speech(text: str, raw: Path, settings: Settings, voice: str) -> None:
    base, key = settings.tts_endpoint()
    if not key:
        raise TTSError("OPENAI_API_KEY (or DOC2VIDEO_TTS_API_KEY) is not set; use --mock to try without a key")
    lang = get_language(settings.target_lang)
    payload: dict[str, object] = {"model": settings.tts_model, "voice": voice, "input": text, "response_format": "wav"}
    instructions = settings.tts_instructions
    if not instructions and "tts" in settings.tts_model and settings.tts_model != "tts-1":
        instructions = f"Speak in natural, clear {lang.name} at a calm, professional narration pace."
    if instructions:
        payload["instructions"] = instructions
    if settings.tts_speed and abs(settings.tts_speed - 1.0) > 0.01:
        payload["speed"] = settings.tts_speed
    response = requests.post(base + "/audio/speech", headers={"Authorization": f"Bearer {key}"},
                             json=payload, timeout=300)
    if not response.ok:
        raise TTSError(f"TTS request failed (HTTP {response.status_code}): {response.text.strip()[:300]}")
    raw.write_bytes(response.content)


def _say(text: str, raw: Path, settings: Settings, voice: str) -> None:
    if not shutil.which("say"):
        raise TTSError("the `say` provider needs macOS")
    if voice in OPENAI_VOICES:
        voice = SAY_VOICES.get(get_language(settings.target_lang).code, "")
    cmd = ["say", "-o", str(raw.with_suffix(".aiff"))]
    if voice:
        cmd += ["-v", voice]
    if settings.tts_speed and abs(settings.tts_speed - 1.0) > 0.01:
        cmd += ["-r", str(int(180 * settings.tts_speed))]
    result = subprocess.run(cmd + [text], capture_output=True, text=True, timeout=300)
    if result.returncode != 0:
        raise TTSError(f"say failed: {result.stderr.strip()[:300]}")
    raw.with_suffix(".aiff").rename(raw)


def _mock(text: str, raw: Path, settings: Settings, voice: str) -> None:
    """A soft tone as long as the text would take to speak; lets the whole pipeline run offline."""
    seconds = get_language(settings.target_lang).speech_seconds(text) / max(0.5, settings.tts_speed or 1.0)
    freq = 200 + (sum(map(ord, voice)) % 5) * 40  # different "speakers" get different pitches
    ffmpeg("-f", "lavfi", "-i", f"sine=frequency={freq}:sample_rate={SAMPLE_RATE}:duration={seconds:.3f}",
           "-af", "volume=0.08,afade=t=in:d=0.05", "-c:a", "pcm_s16le", "-f", "wav", str(raw))


PROVIDERS = {"openai": _openai_speech, "say": _say, "mock": _mock}


def synthesize(text: str, out_wav: Path, settings: Settings, *, voice: str | None = None) -> Path:
    """Speak `text` into a 48 kHz stereo WAV with leading/trailing silence trimmed."""
    provider = PROVIDERS.get(settings.tts_provider)
    if provider is None:
        raise TTSError(f"unknown TTS provider: {settings.tts_provider} (openai, say, mock)")
    raw = out_wav.with_name(out_wav.stem + ".raw")
    provider(text, raw, settings, voice or voice_for(settings))
    try:
        to_wav(raw, out_wav, trim_silence=settings.tts_provider != "mock")
    except MediaError as exc:
        raise TTSError(f"could not decode TTS audio: {exc}") from exc
    finally:
        raw.unlink(missing_ok=True)
    return out_wav
