"""Command-line interface: doc2video report | interview | demo | serve | doctor."""

from __future__ import annotations

import argparse
import json
import os
import shutil
import sys
from dataclasses import replace
from pathlib import Path

from . import __version__
from .config import Settings


def _progress(percent: int, message: str) -> None:
    print(f"[{percent:3d}%] {message}", file=sys.stderr, flush=True)


def _settings(args: argparse.Namespace) -> Settings:
    settings = Settings.from_env()
    if getattr(args, "lang", None):
        settings = replace(settings, target_lang=args.lang)
    if getattr(args, "source_lang", None):
        settings = replace(settings, source_lang=args.source_lang)
    if getattr(args, "size", None):
        width, height = (int(v) for v in args.size.lower().split("x"))
        settings = replace(settings, width=width, height=height)
    if getattr(args, "mock", False):
        settings = settings.with_mock()
    return settings


def _print(result: dict) -> None:
    print(json.dumps(result, ensure_ascii=False, indent=2))


def cmd_report(args: argparse.Namespace) -> int:
    from .pipeline import make_report_video

    source = Path(args.input)
    out = Path(args.output or Path("output") / source.stem)
    result = make_report_video(source, out, _settings(args), style=args.style, audience=args.audience,
                               plan_file=Path(args.plan) if args.plan else None, plan_only=args.plan_only,
                               progress=_progress)
    if result.get("warning"):
        print(f"note: LLM not used ({result['warning']}); narration is taken from the document text.",
              file=sys.stderr)
    _print(result)
    return 0


def cmd_interview(args: argparse.Namespace) -> int:
    from .interview import process_interview

    media = Path(args.input)
    out = Path(args.output or Path("output") / media.stem)
    result = process_interview(media, out, _settings(args), transcript=Path(args.transcript) if args.transcript else None,
                               keep_original=not args.no_original, burn=args.burn, progress=_progress)
    _print(result)
    return 0


def cmd_demo(args: argparse.Namespace) -> int:
    from .demo import make_sample_interview, sample_document
    from .interview import process_interview
    from .pipeline import make_report_video

    settings = _settings(args)
    if not args.real:
        settings = settings.with_mock()
    out = Path(args.output)
    print(f"mode: {'real APIs' if args.real else 'mock (offline, no API key)'}", file=sys.stderr)
    report = make_report_video(sample_document(), out / "report", settings, progress=_progress)
    video, transcript = make_sample_interview(out / "inputs")
    interview = process_interview(video, out / "interview", settings, transcript=transcript, progress=_progress)
    _print({"report": report, "interview": interview})
    return 0


def cmd_serve(args: argparse.Namespace) -> int:
    try:
        import uvicorn
    except ImportError:
        print('The web UI needs extra packages: pip install "doc2video[web]"', file=sys.stderr)
        return 1
    from .server import create_app

    uvicorn.run(create_app(Path(args.data), mock=args.mock), host=args.host, port=args.port)
    return 0


def cmd_doctor(args: argparse.Namespace) -> int:
    from .media import has_filter
    from .render import find_font

    settings = _settings(args)
    checks = {
        "ffmpeg": bool(shutil.which("ffmpeg") and shutil.which("ffprobe")),
        "ffmpeg subtitles filter (for --burn)": bool(shutil.which("ffmpeg")) and has_filter("subtitles"),
        "CJK font": find_font(settings.font) or False,
        "LLM": f"{settings.llm_provider} / {settings.llm_model}",
        "LLM key set": bool(settings.anthropic_api_key if settings.llm_provider == "anthropic" else settings.openai_api_key),
        "TTS": f"{settings.tts_provider} / {settings.tts_model} / voices={','.join(settings.tts_voices)}",
        "STT": f"{settings.stt_provider} / {settings.stt_model}",
        "target language": settings.target_lang,
    }
    for name, value in checks.items():
        mark = "ok " if value else "-- "
        print(f"{mark} {name}: {value}")
    return 0 if checks["ffmpeg"] else 1


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="doc2video", description="Documents, slides and interviews to narrated, subtitled videos.")
    parser.add_argument("--version", action="version", version=f"doc2video {__version__}")
    sub = parser.add_subparsers(dest="command", required=True)

    def common(p: argparse.ArgumentParser) -> None:
        p.add_argument("-o", "--output", help="output folder (default: output/<input name>)")
        p.add_argument("--lang", help="narration / subtitle language (default: ja)")
        p.add_argument("--size", help="video size, e.g. 1280x720 (default: 1920x1080)")
        p.add_argument("--mock", action="store_true", help="run offline without any API (placeholder text and audio)")

    p = sub.add_parser("report", help="document / slides / text -> narrated video")
    p.add_argument("input", help=".pptx .docx .pdf .md .txt or an image")
    common(p)
    p.add_argument("--style", default="", help="tone of the video, e.g. 'ビジネス解説' or '社内研修'")
    p.add_argument("--audience", default="", help="who the video is for")
    p.add_argument("--plan", help="render from an edited plan.json instead of planning again")
    p.add_argument("--plan-only", action="store_true", help="write plan.json / plan.md and stop")
    p.set_defaults(func=cmd_report)

    p = sub.add_parser("interview", help="interview / talk video -> dubbed video with subtitles")
    p.add_argument("input", help="video or audio file")
    common(p)
    p.add_argument("--source-lang", help="language spoken in the input (default: en)")
    p.add_argument("--transcript", help="use an existing .srt / .vtt / .json transcript instead of speech-to-text")
    p.add_argument("--no-original", action="store_true", help="replace the original audio instead of ducking it")
    p.add_argument("--burn", action="store_true", help="burn bilingual subtitles into the picture (needs libass)")
    p.set_defaults(func=cmd_interview)

    p = sub.add_parser("demo", help="run both pipelines on the bundled samples")
    p.add_argument("-o", "--output", default="output/demo")
    p.add_argument("--lang", help="narration / subtitle language (default: ja)")
    p.add_argument("--size", default="1280x720")
    p.add_argument("--real", action="store_true", help="use the configured APIs instead of mock mode")
    p.set_defaults(func=cmd_demo, mock=False)

    p = sub.add_parser("serve", help="start the web UI")
    p.add_argument("--host", default="127.0.0.1")
    p.add_argument("--port", type=int, default=7860)
    p.add_argument("--data", default="output/web", help="where uploads and results are stored")
    p.add_argument("--mock", action="store_true")
    p.set_defaults(func=cmd_serve)

    p = sub.add_parser("doctor", help="check ffmpeg, fonts and API settings")
    p.set_defaults(func=cmd_doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    args = build_parser().parse_args(argv)
    try:
        return args.func(args)
    except KeyboardInterrupt:
        return 130
    except Exception as exc:  # noqa: BLE001 - show a one-line error, not a traceback
        if os.environ.get("DOC2VIDEO_DEBUG"):
            raise
        print(f"error: {exc}", file=sys.stderr)
        return 1
