import json
from dataclasses import replace

import pytest

from doc2video import llm
from doc2video.config import DEFAULT_OPENAI_BASE_URL, Settings
from doc2video.media import atempo_chain


class FakeResponse:
    def __init__(self, payload, status=200):
        self._payload = payload
        self.status_code = status
        self.ok = status < 400
        self.text = json.dumps(payload)
        self.content = b"RIFF"

    def json(self):
        return self._payload


def test_defaults_point_to_apirouter_but_are_configurable(monkeypatch):
    settings = Settings.from_env()
    assert settings.openai_base_url == DEFAULT_OPENAI_BASE_URL
    assert settings.target_lang == "ja"
    monkeypatch.setenv("OPENAI_BASE_URL", "https://api.example.test/v1")
    monkeypatch.setenv("DOC2VIDEO_TARGET_LANG", "en")
    monkeypatch.setenv("DOC2VIDEO_TTS_VOICES", "nova, onyx")
    settings = Settings.from_env()
    assert settings.openai_base_url == "https://api.example.test/v1"
    assert settings.tts_endpoint()[0] == "https://api.example.test/v1"
    assert settings.target_lang == "en"
    assert settings.tts_voices == ["nova", "onyx"]


def test_dotenv_does_not_override_environment(tmp_path, monkeypatch):
    env = tmp_path / ".env"
    env.write_text("OPENAI_API_KEY=from-file\nDOC2VIDEO_LLM_MODEL='m-file'\n# comment\n", encoding="utf-8")
    monkeypatch.setenv("DOC2VIDEO_LLM_MODEL", "m-env")
    settings = Settings.from_env(env)
    assert settings.openai_api_key == "from-file"
    assert settings.llm_model == "m-env"


def test_mock_env(monkeypatch):
    monkeypatch.setenv("DOC2VIDEO_MOCK", "1")
    s = Settings.from_env()
    assert (s.llm_provider, s.tts_provider, s.stt_provider) == ("mock", "mock", "mock")


def test_anthropic_default_model(monkeypatch):
    monkeypatch.setenv("DOC2VIDEO_LLM_PROVIDER", "anthropic")
    assert Settings.from_env().llm_model.startswith("claude-")


def test_openai_request_shape(monkeypatch):
    calls = {}

    def fake_post(url, headers, json, timeout):
        calls.update(url=url, headers=headers, body=json)
        return FakeResponse({"choices": [{"message": {"content": '```json\n{"ok": true}\n```'}}]})

    monkeypatch.setattr(llm.requests, "post", fake_post)
    settings = replace(Settings(), openai_api_key="test-key", openai_base_url="https://x.test/v1/")
    assert llm.chat_json(settings, "sys", "user") == {"ok": True}
    assert calls["url"] == "https://x.test/v1/chat/completions"
    assert calls["headers"]["Authorization"] == "Bearer test-key"
    assert calls["body"]["response_format"] == {"type": "json_object"}


def test_anthropic_request_shape(monkeypatch):
    calls = {}

    def fake_post(url, headers, json, timeout):
        calls.update(url=url, headers=headers, body=json)
        return FakeResponse({"content": [{"type": "text", "text": 'Here: {"a": 1}'}]})

    monkeypatch.setattr(llm.requests, "post", fake_post)
    settings = replace(Settings(), llm_provider="anthropic", anthropic_api_key="test-key",
                       anthropic_base_url="https://y.test", llm_model="claude-x")
    assert llm.chat_json(settings, "sys", "user") == {"a": 1}
    assert calls["url"] == "https://y.test/v1/messages"
    assert calls["headers"]["x-api-key"] == "test-key"
    assert calls["body"]["model"] == "claude-x"


def test_http_error_is_reported(monkeypatch):
    monkeypatch.setattr(llm.requests, "post",
                        lambda *a, **k: FakeResponse({"error": {"message": "quota exceeded"}}, status=429))
    with pytest.raises(llm.LLMError, match="429.*quota exceeded"):
        llm.chat_json(replace(Settings(), openai_api_key="k"), "s", "u")


def test_missing_key_and_mock_are_unavailable():
    with pytest.raises(llm.LLMUnavailable):
        llm.chat_json(Settings(), "s", "u")
    with pytest.raises(llm.LLMUnavailable):
        llm.chat_json(Settings().with_mock(), "s", "u")


def test_parse_json_text_rejects_garbage():
    with pytest.raises(llm.LLMError):
        llm.parse_json_text("no json here")


@pytest.mark.parametrize("speed", [1.2, 2.0, 3.5, 0.3])
def test_atempo_chain_stays_in_range(speed):
    chain = atempo_chain(speed)
    product = 1.0
    for item in chain:
        value = float(item.split("=")[1])
        assert 0.5 <= value <= 2.0
        product *= value
    assert abs(product - speed) < 0.01
