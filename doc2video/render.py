"""Render a video plan: narration audio, captions, slide frames, MP4."""

from __future__ import annotations

import json
import os
from pathlib import Path
from typing import Any, Callable

from PIL import Image, ImageDraw, ImageFont, ImageOps

from .config import Settings
from .languages import Language, get_language
from .media import concat_wavs, ffmpeg, probe_duration, silence
from .subtitles import split_captions, time_captions, write_srt
from .tts import synthesize

Progress = Callable[[int, str], None]

INTRO_SECONDS = 2.5
SCENE_PADDING = 0.5

BG_TOP = (12, 17, 28)
BG_BOTTOM = (20, 30, 48)
ACCENTS = [(0, 210, 255), (46, 91, 255), (64, 196, 132), (238, 188, 84), (232, 82, 98)]
WHITE = (246, 248, 252)
MUTED = (160, 172, 190)
CARD = (30, 40, 60)

FONT_CANDIDATES = [
    # Linux (fonts-noto-cjk)
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/opentype/noto/NotoSansCJK-Regular.ttc",
    "/usr/share/fonts/noto-cjk/NotoSansCJK-Bold.ttc",
    "/usr/share/fonts/google-noto-cjk/NotoSansCJK-Bold.ttc",
    # macOS
    "/System/Library/Fonts/ヒラギノ角ゴシック W6.ttc",
    "/System/Library/Fonts/ヒラギノ角ゴシック W3.ttc",
    "/System/Library/Fonts/Hiragino Sans GB.ttc",
    # Windows
    "C:/Windows/Fonts/YuGothB.ttc",
    "C:/Windows/Fonts/meiryob.ttc",
    "C:/Windows/Fonts/msgothic.ttc",
]


def find_font(preferred: str = "") -> str | None:
    for path in [preferred, *FONT_CANDIDATES]:
        if path and os.path.exists(path):
            return path
    return None


class Painter:
    def __init__(self, settings: Settings, lang: Language):
        self.w, self.h = settings.width, settings.height
        self.s = self.h / 1080
        self.lang = lang
        self.font_path = find_font(settings.font)
        self._cache: dict[int, ImageFont.ImageFont] = {}

    def font(self, size: int) -> ImageFont.ImageFont:
        px = max(8, round(size * self.s))
        if px not in self._cache:
            if self.font_path:
                self._cache[px] = ImageFont.truetype(self.font_path, px)
            else:
                self._cache[px] = ImageFont.load_default(px)
        return self._cache[px]

    def wrap(self, draw: ImageDraw.ImageDraw, text: str, font: ImageFont.ImageFont, width: int,
             max_lines: int) -> list[str]:
        units = list(text) if self.lang.cjk else text.split(" ")
        sep = "" if self.lang.cjk else " "
        lines: list[str] = []
        current = ""
        for unit in units:
            candidate = current + (sep if current else "") + unit
            if current and draw.textlength(candidate, font=font) > width:
                lines.append(current)
                current = unit
            else:
                current = candidate
        if current:
            lines.append(current)
        if len(lines) > max_lines:
            lines = lines[:max_lines]
            lines[-1] = lines[-1][: max(1, len(lines[-1]) - 1)] + "…"
        return lines

    def background(self, index: int) -> Image.Image:
        img = Image.new("RGB", (self.w, self.h), BG_TOP)
        draw = ImageDraw.Draw(img)
        for y in range(0, self.h, 4):
            t = y / self.h
            color = tuple(round(a + (b - a) * t) for a, b in zip(BG_TOP, BG_BOTTOM))
            draw.rectangle((0, y, self.w, y + 4), fill=color)
        accent = ACCENTS[index % len(ACCENTS)]
        draw.rectangle((0, 0, round(10 * self.s), self.h), fill=accent)
        return img

    def intro(self, plan: dict[str, Any]) -> Image.Image:
        img = self.background(0)
        draw = ImageDraw.Draw(img)
        s = self.s
        title_font = self.font(84)
        lines = self.wrap(draw, plan["title"], title_font, round(1500 * s), 3)
        y = self.h / 2 - len(lines) * 55 * s - 40 * s
        for line in lines:
            draw.text((round(180 * s), y), line, font=title_font, fill=WHITE)
            y += 110 * s
        points = (" ・ " if self.lang.cjk else " · ").join(plan.get("key_points") or [])
        point_font = self.font(34)
        py = y + 34 * s
        for line in self.wrap(draw, points, point_font, round(1560 * s), 2):
            draw.text((round(184 * s), py), line, font=point_font, fill=MUTED)
            py += 48 * s
        draw.rectangle((round(180 * s), y + 10 * s, round(420 * s), y + 16 * s), fill=ACCENTS[0])
        return img

    def scene(self, plan: dict[str, Any], scene: dict[str, Any], index: int, total: int,
              image_path: str | None) -> Image.Image:
        img = self.background(index)
        draw = ImageDraw.Draw(img)
        s = self.s
        accent = ACCENTS[index % len(ACCENTS)]
        draw.text((round(90 * s), round(60 * s)), f"{index + 1:02d} / {total:02d}", font=self.font(28), fill=accent)
        draw.text((round(250 * s), round(60 * s)), plan["title"][:60], font=self.font(28), fill=MUTED)
        title_font = self.font(64)
        y = 140 * s
        text_width = round((1000 if image_path else 1700) * s)
        for line in self.wrap(draw, scene["title"], title_font, text_width, 2):
            draw.text((round(90 * s), y), line, font=title_font, fill=WHITE)
            y += 84 * s
        y += 30 * s
        bullet_font = self.font(40)
        for bullet in scene.get("bullets") or []:
            lines = self.wrap(draw, bullet, bullet_font, text_width - round(80 * s), 2)
            height = (len(lines) * 54 + 36) * s
            draw.rounded_rectangle((round(90 * s), y, round(90 * s) + text_width, y + height),
                                   radius=round(18 * s), fill=CARD)
            draw.rounded_rectangle((round(90 * s), y, round(100 * s), y + height), radius=round(4 * s), fill=accent)
            ty = y + 18 * s
            for line in lines:
                draw.text((round(130 * s), ty), line, font=bullet_font, fill=WHITE)
                ty += 54 * s
            y += height + 22 * s
            if y > 760 * s:
                break
        if image_path:
            try:
                with Image.open(image_path) as src:
                    picture = ImageOps.contain(src.convert("RGB"), (round(700 * s), round(620 * s)))
                px = round(1150 * s) + (round(700 * s) - picture.width) // 2
                py = round(150 * s) + (round(620 * s) - picture.height) // 2
                draw.rounded_rectangle((px - 12 * s, py - 12 * s, px + picture.width + 12 * s,
                                        py + picture.height + 12 * s), radius=round(16 * s), fill=CARD)
                img.paste(picture, (px, py))
            except OSError:
                pass
        return img

    def caption(self, base: Image.Image, text: str, progress: float) -> Image.Image:
        img = base.copy()
        draw = ImageDraw.Draw(img, "RGBA")
        s = self.s
        font = self.font(50)
        lines = self.wrap(draw, text, font, round(1600 * s), 2)
        line_h = 66 * s
        box_h = len(lines) * line_h + 40 * s
        top = self.h - box_h - 70 * s
        widest = max(draw.textlength(line, font=font) for line in lines) if lines else 0
        left = (self.w - widest) / 2 - 40 * s
        draw.rounded_rectangle((left, top, self.w - left, top + box_h), radius=round(14 * s), fill=(0, 0, 0, 170))
        y = top + 20 * s
        for line in lines:
            x = (self.w - draw.textlength(line, font=font)) / 2
            draw.text((x, y), line, font=font, fill=WHITE)
            y += line_h
        bar_y = self.h - round(14 * s)
        draw.rectangle((0, bar_y, self.w, self.h), fill=(255, 255, 255, 30))
        draw.rectangle((0, bar_y, round(self.w * progress), self.h), fill=ACCENTS[0] + (220,))
        return img


def render_plan(plan: dict[str, Any], out_dir: Path, settings: Settings,
                progress: Progress = lambda p, m: None) -> dict[str, Any]:
    """Synthesize narration for every scene, then build captions, frames and the final MP4."""
    lang = get_language(plan.get("language") or settings.target_lang)
    audio_dir, frame_dir = out_dir / "audio", out_dir / "frames"
    audio_dir.mkdir(parents=True, exist_ok=True)
    frame_dir.mkdir(parents=True, exist_ok=True)
    scenes = plan["scenes"]

    parts = [silence(audio_dir / "intro.wav", INTRO_SECONDS)]
    timeline: list[dict[str, Any]] = []
    cursor = INTRO_SECONDS
    for index, scene in enumerate(scenes):
        progress(10 + int(50 * index / len(scenes)), f"narration {index + 1}/{len(scenes)}")
        voice = synthesize(scene["narration"], audio_dir / f"scene_{index + 1:02d}.wav", settings)
        speech = probe_duration(voice)
        parts += [voice, silence(audio_dir / f"pad_{index + 1:02d}.wav", SCENE_PADDING)]
        captions = time_captions(split_captions(scene["narration"], lang), cursor, cursor + speech, lang)
        timeline.append({"scene": index, "start": round(cursor, 3), "end": round(cursor + speech + SCENE_PADDING, 3),
                         "captions": captions})
        cursor += speech + SCENE_PADDING
    narration = concat_wavs(parts, out_dir / "narration.wav")
    total = probe_duration(narration)
    all_captions = [c for item in timeline for c in item["captions"]]
    srt = write_srt(all_captions, out_dir / f"subtitles.{lang.code}.srt")

    progress(65, "frames")
    painter = Painter(settings, lang)
    images = plan.get("images") or []
    entries: list[tuple[Path, float]] = []
    intro = frame_dir / "0000_intro.png"
    painter.intro(plan).save(intro)
    entries.append((intro, INTRO_SECONDS))
    for item in timeline:
        scene = scenes[item["scene"]]
        image_no = scene.get("image")
        image_path = images[image_no - 1] if image_no and image_no <= len(images) else None
        base = painter.scene(plan, scene, item["scene"], len(scenes), image_path)
        segment_start = item["start"]
        for cap_index, cap in enumerate(item["captions"]):
            frame = frame_dir / f"{item['scene'] + 1:02d}_{cap_index:03d}.png"
            painter.caption(base, cap["text"], cap["end"] / total).save(frame)
            end = cap["end"] if cap_index < len(item["captions"]) - 1 else item["end"]
            entries.append((frame, end - segment_start))
            segment_start = end
    listing = frame_dir / "frames.txt"
    body = "".join(f"file '{path.resolve().as_posix()}'\nduration {seconds:.3f}\n" for path, seconds in entries)
    # The concat demuxer ignores the last duration unless the last file is repeated.
    listing.write_text(body + f"file '{entries[-1][0].resolve().as_posix()}'\n", encoding="utf-8")

    progress(80, "encoding video")
    video = out_dir / "video.mp4"
    ffmpeg("-f", "concat", "-safe", "0", "-i", str(listing), "-i", str(narration),
           "-vf", f"fps={settings.fps},format=yuv420p", "-c:v", "libx264", "-preset", "veryfast", "-crf", "20",
           "-af", "loudnorm=I=-16:TP=-1.5:LRA=11", "-ar", "48000", "-c:a", "aac", "-b:a", "192k", "-shortest", "-movflags", "+faststart", str(video))
    result = {"video": str(video), "subtitles": str(srt), "narration": str(narration),
              "duration_sec": round(probe_duration(video), 2), "scenes": len(scenes),
              "font": painter.font_path or "(Pillow default: install a CJK font for Japanese text)"}
    (out_dir / "timeline.json").write_text(json.dumps(timeline, ensure_ascii=False, indent=2), encoding="utf-8")
    progress(100, "done")
    return result
