"""Extract text and embedded images from documents and slides."""

from __future__ import annotations

import re
import shutil
import zipfile
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any
from xml.etree import ElementTree as ET

SUPPORTED_EXTENSIONS = {".txt", ".md", ".pdf", ".docx", ".pptx", ".png", ".jpg", ".jpeg", ".webp"}
IMAGE_EXTENSIONS = {".png", ".jpg", ".jpeg", ".webp"}
MIN_IMAGE_BYTES = 1024  # skip tiny bullets, icons and spacer images


@dataclass
class Document:
    title: str
    text: str
    kind: str
    images: list[Path] = field(default_factory=list)
    stats: dict[str, Any] = field(default_factory=dict)


def clean_text(value: str) -> str:
    value = re.sub(r"\r\n?", "\n", value or "")
    value = re.sub(r"[ \t　]+", " ", value)
    value = re.sub(r"\n{3,}", "\n\n", value)
    return value.strip()


REFERENCE_HEADINGS = re.compile(
    r"^#*\s*(参考文献|参考資料|出典|引用|References|Sources|Bibliography|资料来源|参考资料)\s*[:：]?$", re.I
)


def remove_reference_noise(text: str) -> str:
    """Drop URL lines and trailing reference lists: they read badly as narration."""
    lines: list[str] = []
    skipping = False
    for raw in (text or "").splitlines():
        line = clean_text(raw)
        if not line:
            if lines and lines[-1]:
                lines.append("")
            continue
        if REFERENCE_HEADINGS.match(line):
            skipping = True
            continue
        if skipping:
            if line.startswith("#"):  # a new Markdown section resumes the body
                skipping = False
            else:
                continue
        if re.search(r"https?://|www\.", line, re.I):
            continue
        lines.append(line)
    return clean_text("\n".join(lines))


def _xml_paragraphs(raw: bytes) -> list[str]:
    values: list[str] = []
    root = ET.fromstring(raw)
    for paragraph in root.iter():
        if not paragraph.tag.endswith("}p"):
            continue
        parts = [node.text for node in paragraph.iter() if node.tag.endswith("}t") and node.text]
        text = clean_text("".join(parts))
        if text:
            values.append(text)
    return values


def title_from_filename(filename: str) -> str:
    stem = re.sub(r"[_-]+", " ", Path(filename).stem).strip()
    return re.sub(r"\s+", " ", stem)[:80] or "untitled"


def _copy_media(zf: zipfile.ZipFile, prefix: str, assets_dir: Path, label: str) -> list[Path]:
    assets_dir.mkdir(parents=True, exist_ok=True)
    out: list[Path] = []
    for index, name in enumerate(sorted(zf.namelist()), start=1):
        ext = Path(name).suffix.lower()
        if not name.startswith(prefix) or ext not in IMAGE_EXTENSIONS:
            continue
        if zf.getinfo(name).file_size < MIN_IMAGE_BYTES:
            continue
        target = assets_dir / f"{label}_{index:02d}{ext}"
        with zf.open(name) as src, target.open("wb") as dst:
            shutil.copyfileobj(src, dst)
        out.append(target)
    return out


def _slide_number(name: str) -> int:
    match = re.search(r"slide(\d+)\.xml$", name)
    return int(match.group(1)) if match else 0


def extract_pptx(path: Path, assets_dir: Path) -> Document:
    blocks: list[str] = []
    with zipfile.ZipFile(path) as zf:
        slides = sorted((n for n in zf.namelist() if re.match(r"ppt/slides/slide\d+\.xml$", n)), key=_slide_number)
        for index, name in enumerate(slides, start=1):
            values = _xml_paragraphs(zf.read(name))
            if values:
                blocks.append(f"## Slide {index}\n" + "\n".join(values))
        images = _copy_media(zf, "ppt/media/", assets_dir, "slide")
    text = clean_text("\n\n".join(blocks))
    return Document(title_from_filename(path.name), text, "pptx", images,
                    {"slides": len(slides), "images": len(images), "chars": len(text)})


def extract_docx(path: Path, assets_dir: Path) -> Document:
    with zipfile.ZipFile(path) as zf:
        values = _xml_paragraphs(zf.read("word/document.xml"))
        images = _copy_media(zf, "word/media/", assets_dir, "doc")
    text = clean_text("\n".join(values))
    return Document(title_from_filename(path.name), text, "docx", images,
                    {"paragraphs": len(values), "images": len(images), "chars": len(text)})


def extract_pdf(path: Path) -> Document:
    from pypdf import PdfReader

    reader = PdfReader(str(path))
    pages = []
    for index, page in enumerate(reader.pages, start=1):
        text = clean_text(page.extract_text() or "")
        if text:
            pages.append(f"## Page {index}\n{text}")
    body = clean_text("\n\n".join(pages))
    return Document(title_from_filename(path.name), body, "pdf", [], {"pages": len(reader.pages), "chars": len(body)})


MD_IMAGE = re.compile(r"!\[[^\]]*\]\(([^)\s]+)[^)]*\)")


def extract_text_file(path: Path, assets_dir: Path) -> Document:
    text = clean_text(path.read_text(encoding="utf-8", errors="ignore"))
    title = title_from_filename(path.name)
    heading = re.match(r"#\s+(.+)", text)
    if heading:
        title = heading.group(1).strip()[:80]
    images: list[Path] = []
    if path.suffix.lower() == ".md":
        # Local images next to the file, referenced as ![alt](file.png), become figures and are
        # replaced by a "[Figure N]" marker so the planner knows where they belong.
        def figure(match: re.Match[str]) -> str:
            source = (path.parent / match.group(1)).resolve()
            if source.suffix.lower() not in IMAGE_EXTENSIONS or not source.is_file() \
                    or source.parent != path.parent.resolve():
                return ""
            assets_dir.mkdir(parents=True, exist_ok=True)
            target = assets_dir / f"figure_{len(images) + 1:02d}{source.suffix.lower()}"
            shutil.copy2(source, target)
            images.append(target)
            return f"[Figure {len(images)}]"

        text = clean_text(MD_IMAGE.sub(figure, text))
    return Document(title, text, path.suffix.lower().lstrip("."), images, {"images": len(images), "chars": len(text)})


def extract_image(path: Path, assets_dir: Path) -> Document:
    assets_dir.mkdir(parents=True, exist_ok=True)
    target = assets_dir / f"image{path.suffix.lower()}"
    shutil.copy2(path, target)
    return Document(title_from_filename(path.name), "", "image", [target], {"images": 1, "chars": 0})


def extract_document(path: Path, assets_dir: Path) -> Document:
    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        supported = ", ".join(sorted(SUPPORTED_EXTENSIONS))
        raise ValueError(f"unsupported file type {ext!r} (supported: {supported})")
    if ext == ".pptx":
        doc = extract_pptx(path, assets_dir)
    elif ext == ".docx":
        doc = extract_docx(path, assets_dir)
    elif ext == ".pdf":
        doc = extract_pdf(path)
    elif ext in {".txt", ".md"}:
        doc = extract_text_file(path, assets_dir)
    else:
        doc = extract_image(path, assets_dir)
    doc.text = remove_reference_noise(doc.text)
    return doc
