from doc2video.languages import get_language, split_sentences
from doc2video.subtitles import parse_subtitles, split_captions, srt_time, time_captions, write_srt

JA = get_language("ja")
EN = get_language("en")


def test_japanese_captions_never_start_with_punctuation():
    text = ("導入前と導入後で、作業時間と手戻りの回数を記録して比較できるようにしておきます。"
            "サンプルのチームでは、4 週間で一件あたりの作業時間がおよそ半分になりました。")
    chunks = split_captions(text, JA)
    assert len(chunks) >= 3
    assert "".join(chunks).replace("、", "") == text.replace("、", "")
    for chunk in chunks:
        assert chunk[0] not in "。、！？"
        assert len(chunk) <= JA.caption_max * 1.25 + 2


def test_short_sentence_stays_whole():
    assert split_captions("これは短い文です。", JA) == ["これは短い文です。"]


def test_english_captions_split_on_words():
    text = "The biggest change is that one developer can now ship what used to take a whole team of people."
    chunks = split_captions(text, EN)
    assert " ".join(chunks) == text
    assert all(len(c) <= 42 for c in chunks)


def test_latin_text_in_cjk_language_uses_word_mode():
    chunks = split_captions("[ja] Thanks for joining us. What changed for small teams this year?", JA)
    assert all(not c.startswith((".", "s ")) for c in chunks)
    assert "Thanks for joining us." in chunks[0]


def test_time_captions_cover_the_span_in_order():
    caps = time_captions(["一つ目の字幕です。", "二つ目", "三つ目の少し長い字幕です。"], 2.0, 8.0, JA)
    assert caps[0]["start"] == 2.0
    assert abs(caps[-1]["end"] - 8.0) < 0.01
    assert all(a["end"] <= b["start"] + 1e-6 for a, b in zip(caps, caps[1:]))


def test_srt_round_trip(tmp_path):
    caps = [{"start": 0.5, "end": 2.25, "text": "こんにちは"}, {"start": 3661.0, "end": 3662.5, "text": "Bob: hi"}]
    path = write_srt(caps, tmp_path / "a.srt")
    assert srt_time(3661.0) == "01:01:01,000"
    parsed = parse_subtitles(path.read_text(encoding="utf-8"))
    assert parsed[0] == {"start": 0.5, "end": 2.25, "text": "こんにちは", "speaker": "A"}
    assert parsed[1]["speaker"] == "Bob" and parsed[1]["text"] == "hi"


def test_parse_webvtt():
    vtt = "WEBVTT\n\n00:01.000 --> 00:03.500\n<v Alice>Hello there\n\n00:04.000 --> 00:05.000\n[Host]: Welcome\n"
    segs = parse_subtitles(vtt)
    assert segs[0]["start"] == 1.0 and segs[0]["end"] == 3.5 and segs[0]["text"] == "Hello there"
    assert segs[1]["speaker"] == "Host"


def test_split_sentences_mixed():
    assert split_sentences("一つ目。二つ目！\nThird one. Fourth?") == ["一つ目。", "二つ目！", "Third one.", "Fourth?"]


def test_unknown_language_is_word_based():
    lang = get_language("fr")
    assert not lang.cjk and lang.name == "fr"
    assert get_language("jp").code == "ja"
