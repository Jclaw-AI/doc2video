from dataclasses import replace

import pytest

from conftest import requires_ffmpeg
from doc2video import interview
from doc2video.config import Settings
from doc2video.demo import INTERVIEW_SRT, make_sample_interview
from doc2video.media import has_audio, probe_duration, run
from doc2video.stt import coalesce, load_transcript
from doc2video.subtitles import parse_subtitles


def test_coalesce_joins_open_sentences_of_same_speaker():
    segs = coalesce([
        {"start": 0, "end": 2, "text": "So what we", "speaker": "A"},
        {"start": 2, "end": 4, "text": "found was this.", "speaker": "A"},
        {"start": 4, "end": 5, "text": "Really", "speaker": "B"},
        {"start": 5, "end": 6, "text": "interesting.", "speaker": "A"},
    ])
    assert [s["text"] for s in segs] == ["So what we found was this.", "Really", "interesting."]
    assert [s["id"] for s in segs] == [0, 1, 2]


def test_load_json_transcript(tmp_path):
    path = tmp_path / "t.json"
    path.write_text('{"segments": [{"start": 0, "end": 1.5, "text": " Hi "}, {"start": 2, "end": 3, "text": ""}]}')
    assert load_transcript(path) == [{"start": 0.0, "end": 1.5, "text": "Hi", "speaker": "A"}]


def test_translate_with_llm_batches(monkeypatch):
    calls = []

    def fake_chat(settings, system, user, **kwargs):
        import json

        items = json.loads(user)["items"]
        calls.append(len(items))
        assert "English" in system and "Japanese" in system
        return {"items": [{"id": i["id"], "text": f"訳{i['id']}"} for i in items if i["id"] != 1]}

    monkeypatch.setattr(interview, "chat_json", fake_chat)
    segs = [{"id": i, "start": i, "end": i + 1, "text": f"line {i}"} for i in range(35)]
    interview.translate_segments(segs, replace(Settings(), openai_api_key="k"), lambda p, m: None)
    assert calls == [30, 5]
    assert segs[0]["translation"] == "訳0"
    assert segs[1]["translation"] == "[ja] line 1"  # missing item: keep the source, marked


def test_translate_error_is_raised_when_not_mock(monkeypatch):
    def broken(*a, **k):
        raise interview.LLMError("HTTP 401")

    monkeypatch.setattr(interview, "chat_json", broken)
    with pytest.raises(interview.InterviewError, match="401"):
        interview.translate_segments([{"id": 0, "start": 0, "end": 1, "text": "x"}],
                                     replace(Settings(), openai_api_key="k"), lambda p, m: None)


def test_sample_transcript_has_two_speakers():
    speakers = {s["speaker"] for s in parse_subtitles(INTERVIEW_SRT)}
    assert speakers == {"Host", "Guest"}


@requires_ffmpeg
def test_interview_end_to_end_mock(tmp_path, mock_settings):
    video, transcript = make_sample_interview(tmp_path / "in")
    settings = replace(mock_settings, tts_voices=["voice-a", "voice-b"])
    result = interview.process_interview(video, tmp_path / "out", settings, transcript=transcript)
    out = tmp_path / "out" / "dubbed.ja.mp4"
    assert result["video"] == str(out) and result["segments"] == 4
    assert abs(probe_duration(out) - 20.0) < 0.5
    assert has_audio(out)
    streams = run(["ffprobe", "-v", "error", "-show_entries", "stream=codec_type", "-of", "csv=p=0", str(out)]).stdout.split()
    assert streams.count("subtitle") == 2
    ja = parse_subtitles((tmp_path / "out" / "subtitles.ja.srt").read_text(encoding="utf-8"))
    assert ja and all(a["end"] <= b["start"] + 0.01 for a, b in zip(ja, ja[1:]))
    import json

    segs = json.loads((tmp_path / "out" / "segments.json").read_text(encoding="utf-8"))
    assert {s["voice"] for s in segs} == {"voice-a", "voice-b"}  # one voice per speaker
    for seg, nxt in zip(segs, segs[1:]):
        assert seg["dub_end"] <= nxt["dub_start"] + 0.01  # dubbed lines never overlap
    assert "Dialogue: 0," in (tmp_path / "out" / "subtitles.bilingual.ass").read_text(encoding="utf-8")


@requires_ffmpeg
def test_audio_only_input(tmp_path, mock_settings):
    audio = tmp_path / "talk.m4a"
    run(["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i", "sine=frequency=300:duration=8", str(audio)])
    result = interview.process_interview(audio, tmp_path / "out", mock_settings)
    assert result["audio"].endswith("dubbed.ja.m4a")
    assert result["segments"] >= 1
