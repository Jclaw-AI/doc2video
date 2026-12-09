from dataclasses import replace

from doc2video import planner
from doc2video.config import Settings
from doc2video.ingest import Document
from doc2video.llm import LLMError

DOC_TEXT = """## はじめに
これは導入です。目的を説明します。

## データ
[Figure 1]
売上は前年より 12% 増えました。理由は二つあります。
"""


def doc(images=1):
    return Document("テスト資料", DOC_TEXT, "md", [f"/tmp/fig{i}.png" for i in range(images)])


def test_fallback_plan_follows_sections_and_figures():
    plan = planner.build_plan(doc(), Settings().with_mock())
    assert plan["source"] == "fallback"
    assert [s["title"] for s in plan["scenes"]] == ["はじめに", "データ"]
    assert plan["scenes"][1]["image"] == 1 and plan["scenes"][0]["image"] is None
    assert "[Figure" not in plan["scenes"][1]["narration"]
    assert "12%" in plan["scenes"][1]["narration"]
    assert plan["language"] == "ja"
    assert plan["estimated_sec"] > 0


def test_fallback_merges_when_too_many_scenes():
    text = "\n\n".join(f"## 章 {i}\n本文 {i} です。" for i in range(40))
    plan = planner.build_plan(Document("t", text, "md"), Settings().with_mock(), max_scenes=10)
    assert len(plan["scenes"]) <= 10
    assert "本文 39 です。" in plan["scenes"][-1]["narration"]


def test_llm_plan_is_normalized(monkeypatch):
    def fake_chat(settings, system, user, **kwargs):
        assert "Japanese" in system
        assert "[Figure 1]" in user
        return {"title": "新しいタイトル", "key_points": ["要点"], "scenes": [
            {"title": "導入", "narration": "ナレーション：こんにちは。", "bullets": ["a", "", "b"], "image": 1},
            {"title": "空", "narration": ""},
            {"title": "画像番号が不正", "narration": "二つ目のシーンです。", "bullets": [], "image": 9},
            "not a dict",
        ]}

    monkeypatch.setattr(planner, "chat_json", fake_chat)
    plan = planner.build_plan(doc(), replace(Settings(), openai_api_key="k"))
    assert plan["source"] == "llm" and plan["title"] == "新しいタイトル"
    assert [s["id"] for s in plan["scenes"]] == ["01", "02"]
    assert plan["scenes"][0]["narration"] == "こんにちは。"
    assert plan["scenes"][0]["bullets"] == ["a", "b"]
    assert plan["scenes"][1]["image"] is None


def test_llm_error_falls_back(monkeypatch):
    def broken(*a, **k):
        raise LLMError("HTTP 500")

    monkeypatch.setattr(planner, "chat_json", broken)
    plan = planner.build_plan(doc(), replace(Settings(), openai_api_key="k"))
    assert plan["source"] == "fallback" and "500" in plan["warning"]


def test_target_language_is_configurable(monkeypatch):
    seen = {}
    monkeypatch.setattr(planner, "chat_json", lambda s, system, user, **k: seen.update(system=system) or
                        {"scenes": [{"title": "Intro", "narration": "Hello world, this is a test."}]})
    plan = planner.build_plan(doc(0), replace(Settings(), openai_api_key="k", target_lang="en"))
    assert "English" in seen["system"]
    assert plan["language"] == "en"


def test_assign_images_spreads_unused():
    scenes = [{"image": None} for _ in range(4)]
    planner.assign_images(scenes, 2)
    assert [s["image"] for s in scenes] == [1, None, 2, None]


def test_markdown_export():
    md = planner.plan_to_markdown(planner.build_plan(doc(), Settings().with_mock()))
    assert md.startswith("# テスト資料") and "## 02 データ" in md
