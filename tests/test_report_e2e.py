import json

from conftest import make_pptx, requires_ffmpeg
from doc2video.demo import sample_document
from doc2video.media import has_audio, probe_duration
from doc2video.pipeline import make_report_video


@requires_ffmpeg
def test_sample_document_to_video(tmp_path, mock_settings):
    result = make_report_video(sample_document(), tmp_path / "out", mock_settings)
    video = tmp_path / "out" / "video.mp4"
    assert result["video"] == str(video) and video.stat().st_size > 10_000
    assert has_audio(video)
    assert abs(probe_duration(video) - probe_duration(tmp_path / "out" / "narration.wav")) < 0.5
    srt = (tmp_path / "out" / "subtitles.ja.srt").read_text(encoding="utf-8")
    assert "生成 AI" in srt
    plan = json.loads((tmp_path / "out" / "plan.json").read_text(encoding="utf-8"))
    assert any(scene.get("image") for scene in plan["scenes"])


@requires_ffmpeg
def test_edited_plan_is_rendered_without_planning(tmp_path, mock_settings):
    make_report_video(sample_document(), tmp_path / "a", mock_settings, plan_only=True)
    plan = json.loads((tmp_path / "a" / "plan.json").read_text(encoding="utf-8"))
    plan["scenes"] = plan["scenes"][:1]
    plan["scenes"][0]["narration"] = "編集したナレーションです。"
    edited = tmp_path / "edited.json"
    edited.write_text(json.dumps(plan, ensure_ascii=False), encoding="utf-8")
    result = make_report_video(sample_document(), tmp_path / "b", mock_settings, plan_file=edited)
    assert result["scenes"] == 1
    assert "編集したナレーション" in (tmp_path / "b" / "subtitles.ja.srt").read_text(encoding="utf-8")


def test_plan_only_needs_no_ffmpeg(tmp_path, mock_settings):
    deck = make_pptx(tmp_path / "deck.pptx", [["四半期レビュー", "売上は 10% 増加しました。"], ["次の一手", "採用を強化します。"]])
    result = make_report_video(deck, tmp_path / "out", mock_settings, plan_only=True)
    assert "video" not in result
    assert (tmp_path / "out" / "plan.md").exists()
