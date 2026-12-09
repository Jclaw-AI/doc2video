"""Turn extracted document text into a scene-by-scene video plan (narration + on-screen points)."""

from __future__ import annotations

import json
import re
from datetime import datetime, timezone
from typing import Any

from .config import Settings
from .ingest import Document
from .languages import Language, get_language, split_sentences
from .llm import LLMError, chat_json

MAX_SCENES = 18
MAX_SOURCE_CHARS = 60_000

SYSTEM_PROMPT = """You are an experienced documentary editor and narration writer.
Read the whole source material, then write a narration script that flows naturally
from opening to conclusion, split into scenes along natural topic boundaries.

Rules:
1. All audience-facing text (title, narration, bullets) must be written in {lang}.
2. The narration is exactly what the viewer hears. Never write production notes such as
   "this section explains" or "on this slide".
3. Keep every key fact, number, condition and caveat. Do not invent facts, numbers or claims
   that are not in the source. Rephrase freely so it sounds natural when spoken.
4. The number of scenes follows the content: usually 3 to {max_scenes}. Short material makes a short video.
5. bullets are 2 to 4 very short on-screen points per scene (max ~20 characters each in CJK,
   ~6 words otherwise).
6. If the source contains images (shown as [Figure N] where they appear, or listed at the top),
   set "image" to the number N of the image that best illustrates a scene, or null. Never
   mention the markers in narration.
7. Return only JSON:
{{"title": "...", "key_points": ["..."], "scenes": [{{"title": "...", "narration": "...", "bullets": ["..."], "image": null}}]}}"""


def _clean(value: Any) -> str:
    return re.sub(r"\s+", " ", str(value or "")).strip()


def shorten(text: str, lang: Language, limit: int | None = None) -> str:
    text = _clean(text).rstrip("。.、,")
    limit = limit or (20 if lang.cjk else 48)
    if len(text) <= limit:
        return text
    cut = text[:limit]
    if not lang.cjk and " " in cut:
        cut = cut.rsplit(" ", 1)[0]
    return cut + "…"


def _sections(text: str) -> list[tuple[str, list[str]]]:
    """Split text into (heading, sentences) using Markdown headings and slide/page markers."""
    sections: list[tuple[str, list[str]]] = []
    heading = ""
    body: list[str] = []
    for line in text.splitlines():
        match = re.match(r"^#{1,6}\s+(.+)$", line.strip())
        if match:
            if body:
                sections.append((heading, body))
            heading, body = match.group(1).strip(), []
            continue
        body.extend(split_sentences(line))
    if body:
        sections.append((heading, body))
    return sections


FIGURE = re.compile(r"^\[Figure (\d+)\]$")


def _bullet(sentence: str, lang: Language) -> str:
    """First clause of a sentence if it is a sensible length, otherwise a shortened sentence."""
    clause = re.split(r"[、。，,:：]", sentence)[0].strip()
    if 4 <= len(clause) <= (20 if lang.cjk else 48):
        return clause
    return shorten(sentence, lang)


def fallback_plan(doc: Document, lang: Language, max_scenes: int = MAX_SCENES) -> dict[str, Any]:
    """Rule-based plan used when no LLM is configured: narration is the source text itself."""
    target = 120 if lang.cjk else 70  # characters (CJK) or words per scene, ~15-25 s of speech
    scenes: list[dict[str, Any]] = []
    for heading, sentences in _sections(doc.text):
        if re.fullmatch(r"(Slide|Page)\s+\d+", heading):
            heading = ""
        figures = [int(m.group(1)) for s in sentences if (m := FIGURE.match(s))]
        sentences = [s for s in sentences if not FIGURE.match(s)]
        chunk: list[str] = []
        section_scenes: list[dict[str, Any]] = []
        for sentence in sentences:
            if chunk and lang.length(" ".join(chunk)) + lang.length(sentence) > target:
                section_scenes.append({"title": heading, "sentences": chunk})
                chunk = []
            chunk.append(sentence)
        if chunk:
            section_scenes.append({"title": heading, "sentences": chunk})
        for scene, image in zip(section_scenes, figures):
            scene["image"] = image
        scenes += section_scenes
    if not scenes:
        scenes = [{"title": doc.title, "sentences": [doc.title]}]
    if len(scenes) > max_scenes:  # merge neighbours until the video fits
        merged: list[dict[str, Any]] = []
        per = -(-len(scenes) // max_scenes)
        for i in range(0, len(scenes), per):
            group = scenes[i : i + per]
            merged.append({"title": group[0]["title"], "sentences": [s for g in group for s in g["sentences"]],
                           "image": next((g["image"] for g in group if g.get("image")), None)})
        scenes = merged
    joiner = "" if lang.cjk else " "
    out = []
    for scene in scenes:
        sentences = scene["sentences"]
        title = scene["title"] or sentences[0]
        bullets = [_bullet(s, lang) for s in sentences if s != title][:3] or [shorten(title, lang)]
        out.append({"title": shorten(title, lang, 24 if lang.cjk else 60), "narration": joiner.join(sentences),
                    "bullets": bullets, "image": scene.get("image")})
    return {"title": doc.title, "key_points": [shorten(s["title"], lang) for s in out][:6], "scenes": out}


def llm_plan(doc: Document, settings: Settings, lang: Language, *, style: str, audience: str,
             max_scenes: int) -> dict[str, Any]:
    image_note = f"\nThe source contains {len(doc.images)} images, numbered 1 to {len(doc.images)}." if doc.images else ""
    user = (
        f"Video title (rewrite in {lang.name} if needed): {doc.title}\n"
        f"Audience: {audience or 'general'}\nStyle: {style or 'clear, professional explainer'}"
        f"{image_note}\n\nSource material ({doc.kind}):\n{doc.text[:MAX_SOURCE_CHARS]}"
    )
    return chat_json(settings, SYSTEM_PROMPT.format(lang=lang.name, max_scenes=max_scenes), user)


def normalize_plan(raw: dict[str, Any], doc: Document, lang: Language, max_scenes: int) -> list[dict[str, Any]]:
    scenes: list[dict[str, Any]] = []
    for item in (raw.get("scenes") or [])[:max_scenes]:
        if not isinstance(item, dict):
            continue
        narration = re.sub(r"^(Narration|ナレーション)\s*[:：]\s*", "", _clean(item.get("narration")))
        if not narration:
            continue
        bullets = [shorten(b, lang) for b in (item.get("bullets") or []) if _clean(b)][:4]
        image = item.get("image")
        image = image if isinstance(image, int) and 1 <= image <= len(doc.images) else None
        scenes.append({"title": shorten(item.get("title") or narration, lang, 24 if lang.cjk else 60),
                       "narration": narration, "bullets": bullets, "image": image})
    return scenes


def assign_images(scenes: list[dict[str, Any]], image_count: int) -> None:
    """Scenes the LLM did not illustrate get the remaining source images, spread evenly."""
    used = {s["image"] for s in scenes if s.get("image")}
    free = [i for i in range(1, image_count + 1) if i not in used]
    empty = [s for s in scenes if not s.get("image")]
    if not free or not empty:
        return
    step = max(1, len(empty) // len(free))
    for slot, image in zip(range(0, len(empty), step), free):
        empty[slot]["image"] = image


def build_plan(doc: Document, settings: Settings, *, style: str = "", audience: str = "",
               max_scenes: int = MAX_SCENES) -> dict[str, Any]:
    lang = get_language(settings.target_lang)
    source = "llm"
    warning = ""
    try:
        raw = llm_plan(doc, settings, lang, style=style, audience=audience, max_scenes=max_scenes)
        scenes = normalize_plan(raw, doc, lang, max_scenes)
        if not scenes:
            raise LLMError("the model returned no usable scenes")
    except LLMError as exc:  # includes LLMUnavailable (mock mode / no key)
        raw, source, warning = fallback_plan(doc, lang, max_scenes), "fallback", str(exc)
        scenes = raw["scenes"]
    assign_images(scenes, len(doc.images))
    for index, scene in enumerate(scenes, start=1):
        scene["id"] = f"{index:02d}"
        scene["estimated_sec"] = round(lang.speech_seconds(scene["narration"]), 1)
    return {
        "version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        "title": _clean(raw.get("title")) or doc.title,
        "language": lang.code,
        "source": source,
        "warning": warning,
        "key_points": [shorten(p, lang, 40) for p in (raw.get("key_points") or []) if _clean(p)][:6],
        "images": [str(p) for p in doc.images],
        "estimated_sec": round(sum(s["estimated_sec"] for s in scenes), 1),
        "scenes": scenes,
    }


def plan_to_markdown(plan: dict[str, Any]) -> str:
    lines = [f"# {plan['title']}", "", f"- language: {plan['language']}",
             f"- estimated: {plan['estimated_sec']} s", f"- source: {plan['source']}", ""]
    for scene in plan["scenes"]:
        lines += [f"## {scene['id']} {scene['title']}", ""]
        lines += [f"- {b}" for b in scene["bullets"]]
        if scene.get("image"):
            lines.append(f"- image: {scene['image']}")
        lines += ["", scene["narration"], ""]
    return "\n".join(lines)


def load_plan(text: str) -> dict[str, Any]:
    plan = json.loads(text)
    if not isinstance(plan.get("scenes"), list) or not plan["scenes"]:
        raise ValueError("plan has no scenes")
    return plan
