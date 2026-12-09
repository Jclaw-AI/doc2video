"""High-level entry point for document / slide videos."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Any, Callable

from .config import Settings
from .ingest import extract_document
from .media import require_ffmpeg
from .planner import build_plan, load_plan, plan_to_markdown
from .render import render_plan

Progress = Callable[[int, str], None]


def make_report_video(source: Path, out_dir: Path, settings: Settings, *, style: str = "", audience: str = "",
                      plan_file: Path | None = None, plan_only: bool = False,
                      progress: Progress = lambda p, m: None) -> dict[str, Any]:
    """Document -> plan.json (+ plan.md) -> narrated, subtitled video.mp4.

    Edit plan.json and pass it back with plan_file to re-render without calling the LLM again.
    """
    out_dir.mkdir(parents=True, exist_ok=True)
    if plan_file:
        plan = load_plan(plan_file.read_text(encoding="utf-8"))
    else:
        progress(2, "reading document")
        doc = extract_document(source, out_dir / "assets")
        progress(5, "planning scenes")
        plan = build_plan(doc, settings, style=style, audience=audience)
    (out_dir / "plan.json").write_text(json.dumps(plan, ensure_ascii=False, indent=2), encoding="utf-8")
    (out_dir / "plan.md").write_text(plan_to_markdown(plan), encoding="utf-8")
    result: dict[str, Any] = {"plan": str(out_dir / "plan.json"), "plan_source": plan.get("source"),
                              "warning": plan.get("warning", "")}
    if plan_only:
        return result
    require_ffmpeg()
    result.update(render_plan(plan, out_dir, settings, progress))
    return result
