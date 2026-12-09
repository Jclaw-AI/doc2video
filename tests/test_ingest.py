import pytest

from conftest import make_docx, make_pptx, png_bytes
from doc2video.ingest import extract_document, remove_reference_noise


def test_pptx_text_and_images(tmp_path):
    path = make_pptx(tmp_path / "deck.pptx", [["タイトル", "要点 A"], [], ["まとめ"]])
    doc = extract_document(path, tmp_path / "assets")
    assert doc.kind == "pptx"
    assert "## Slide 1\nタイトル\n要点 A" in doc.text
    assert "## Slide 3\nまとめ" in doc.text
    assert len(doc.images) == 1 and doc.images[0].exists()


def test_slides_sorted_numerically(tmp_path):
    path = make_pptx(tmp_path / "many.pptx", [[f"s{i}"] for i in range(1, 12)], with_image=False)
    doc = extract_document(path, tmp_path / "assets")
    assert doc.text.index("s2") < doc.text.index("s10")


def test_docx(tmp_path):
    doc = extract_document(make_docx(tmp_path / "memo.docx", ["一段落目", "二段落目"]), tmp_path / "assets")
    assert doc.text == "一段落目\n二段落目"
    assert doc.title == "memo"


def test_markdown_title_and_figures(tmp_path):
    (tmp_path / "fig.png").write_bytes(png_bytes())
    md = tmp_path / "note.md"
    md.write_text("# 見出しタイトル\n\n本文です。\n\n![図](fig.png)\n\n![remote](https://example.com/x.png)\n"
                  "![outside](../secret.png)\n", encoding="utf-8")
    doc = extract_document(md, tmp_path / "assets")
    assert doc.title == "見出しタイトル"
    assert "[Figure 1]" in doc.text
    assert "example.com" not in doc.text and "secret" not in doc.text
    assert len(doc.images) == 1


def test_reference_list_and_urls_are_removed():
    text = "本文一。\nhttps://example.com を参照\n本文二。\n\n参考文献\n文献 A\n文献 B\n# 次の章\n続き。"
    cleaned = remove_reference_noise(text)
    assert "本文一。" in cleaned and "本文二。" in cleaned and "続き。" in cleaned
    assert "example.com" not in cleaned and "文献 A" not in cleaned


def test_unsupported_extension(tmp_path):
    path = tmp_path / "a.xlsx"
    path.write_bytes(b"x")
    with pytest.raises(ValueError):
        extract_document(path, tmp_path)
