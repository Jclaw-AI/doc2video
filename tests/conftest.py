import shutil
import zipfile
from dataclasses import replace
from pathlib import Path

import pytest

from doc2video.config import Settings

requires_ffmpeg = pytest.mark.skipif(not shutil.which("ffmpeg"), reason="ffmpeg not installed")


@pytest.fixture(autouse=True)
def clean_env(monkeypatch, tmp_path):
    """Tests never read the developer's .env or real keys."""
    for key in list(__import__("os").environ):
        if key.startswith(("DOC2VIDEO_", "OPENAI_", "ANTHROPIC_")):
            monkeypatch.delenv(key, raising=False)
    monkeypatch.chdir(tmp_path)


@pytest.fixture
def mock_settings():
    return replace(Settings().with_mock(), width=640, height=360, fps=10)


PNG_HEADER = b"\x89PNG\r\n\x1a\n"


def png_bytes(size: int = 2048) -> bytes:
    from io import BytesIO

    from PIL import Image

    buf = BytesIO()
    Image.effect_noise((64, 64), 80).convert("RGB").save(buf, "PNG")
    data = buf.getvalue()
    assert len(data) > 1024
    return data


def make_pptx(path: Path, slides: list[list[str]], with_image: bool = True) -> Path:
    ns = 'xmlns:a="http://schemas.openxmlformats.org/drawingml/2006/main" xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'
    with zipfile.ZipFile(path, "w") as zf:
        for index, paragraphs in enumerate(slides, start=1):
            body = "".join(f"<a:p><a:r><a:t>{text}</a:t></a:r></a:p>" for text in paragraphs)
            zf.writestr(f"ppt/slides/slide{index}.xml", f"<p:sld {ns}><p:cSld><p:spTree>{body}</p:spTree></p:cSld></p:sld>")
        if with_image:
            zf.writestr("ppt/media/image1.png", png_bytes())
            zf.writestr("ppt/media/tiny.png", PNG_HEADER)  # too small: skipped
    return path


def make_docx(path: Path, paragraphs: list[str]) -> Path:
    ns = 'xmlns:w="http://schemas.openxmlformats.org/wordprocessingml/2006/main"'
    body = "".join(f"<w:p><w:r><w:t>{text}</w:t></w:r></w:p>" for text in paragraphs)
    with zipfile.ZipFile(path, "w") as zf:
        zf.writestr("word/document.xml", f"<w:document {ns}><w:body>{body}</w:body></w:document>")
    return path
