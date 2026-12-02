"""The AI layer picks the right provider and sends DeepSeek the image in the documented shape.

No real API calls: the HTTP request is captured and answered locally.
"""
import json

import pytest

from guideai import ai


@pytest.fixture(autouse=True)
def clean_env(monkeypatch):
    for k in ("ANTHROPIC_API_KEY", "DEEPSEEK_API_KEY", "GUIDEAI_PROVIDER", "GUIDEAI_MODEL"):
        monkeypatch.delenv(k, raising=False)


def test_provider_choice(monkeypatch):
    assert ai.provider() is None and not ai.available()
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    assert ai.provider() == "deepseek" and ai.model() == "deepseek-flash"
    monkeypatch.setenv("ANTHROPIC_API_KEY", "sk-ant-test")
    assert ai.provider() == "anthropic"
    monkeypatch.setenv("GUIDEAI_PROVIDER", "deepseek")
    assert ai.provider() == "deepseek"


def test_env_file(tmp_path, monkeypatch):
    f = tmp_path / ".env"
    f.write_text("# my keys\nDEEPSEEK_API_KEY = 'sk-from-file'\n", encoding="utf-8")
    ai.load_env_file(f)
    assert ai.provider() == "deepseek"
    monkeypatch.delenv("DEEPSEEK_API_KEY")


def test_deepseek_request_shape(monkeypatch):
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    sent = {}

    class Resp:
        status_code = 200
        def json(self):
            reply = {"problem": "y = x^2 sin(3x)", "lines": [{"text": "v' = cos(3x)", "box": [0.1, 0.4, 0.3, 0.45]}]}
            return {"choices": [{"message": {"content": "```json\n" + json.dumps(reply) + "\n```"}}]}

    def fake_post(url, headers, json, timeout):
        sent.update(url=url, headers=headers, body=json)
        return Resp()

    import httpx
    monkeypatch.setattr(httpx, "post", fake_post)
    out = ai.transcribe(b"\x89PNG fake", "image/png")
    assert sent["url"] == "https://api.deepseek.com/chat/completions"
    assert sent["headers"]["Authorization"] == "Bearer sk-test"
    body = sent["body"]
    assert body["model"] == "deepseek-flash"
    parts = body["messages"][0]["content"]
    assert parts[0]["type"] == "text"
    assert parts[1]["type"] == "image_url" and parts[1]["image_url"]["url"].startswith("data:image/png;base64,")
    assert out["problem"] == "y = x^2 sin(3x)" and out["lines"][0]["box"] == [0.1, 0.4, 0.3, 0.45]


def test_clear_message_without_key():
    with pytest.raises(ai.AIUnavailable, match="DEEPSEEK_API_KEY"):
        ai.transcribe(b"x")
