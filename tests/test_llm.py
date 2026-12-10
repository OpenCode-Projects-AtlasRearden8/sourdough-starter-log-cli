import io
import json
import urllib.error

import pytest

from sourdough_log import llm
from sourdough_log.store import add_bake, empty_log


class FakeResponse(io.BytesIO):
    def __enter__(self):
        return self

    def __exit__(self, *args):
        self.close()
        return False


def _sample():
    data = empty_log()
    add_bake(
        data, hydration=70, bulk_hours=4, temp_f=70, oven_spring=3,
        crumb=3, sourness=3, score=7, timestamp="2026-12-01T10:00",
    )
    add_bake(
        data, hydration=78, bulk_hours=5, temp_f=72, oven_spring=4,
        crumb=4, sourness=2, score=9, timestamp="2026-12-05T10:00",
    )
    return data


def test_build_prompt_mentions_changes_and_suggestions():
    prompt = llm.build_prompt(_sample())
    assert "2 bakes" in prompt
    assert "bake-0001 -> bake-0002" in prompt
    assert "one concrete next adjustment" in prompt


def test_summarize_parses_openai_response(monkeypatch):
    captured = {}

    def fake_urlopen(request, timeout):
        captured["url"] = request.full_url
        captured["body"] = json.loads(request.data.decode("utf-8"))
        reply = {
            "choices": [
                {"message": {"content": "  Extend bulk by 30 minutes.  "}}
            ]
        }
        return FakeResponse(json.dumps(reply).encode("utf-8"))

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    text = llm.summarize(_sample(), base_url="http://localhost:9999/v1", model="test-model")
    assert text == "Extend bulk by 30 minutes."
    assert captured["url"] == "http://localhost:9999/v1/chat/completions"
    assert captured["body"]["model"] == "test-model"
    assert captured["body"]["stream"] is False


def test_summarize_adds_bearer_key_when_provided(monkeypatch):
    seen = {}

    def fake_urlopen(request, timeout):
        seen["auth"] = request.get_header("Authorization")
        reply = {"choices": [{"message": {"content": "ok"}}]}
        return FakeResponse(json.dumps(reply).encode("utf-8"))

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    llm.summarize(_sample(), base_url="http://example.test/v1", api_key="test-key")
    assert seen["auth"] == "Bearer test-key"


def test_summarize_raises_helpful_error_when_unreachable(monkeypatch):
    def fake_urlopen(request, timeout):
        raise urllib.error.URLError("connection refused")

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError, match="Could not reach the LLM endpoint"):
        llm.summarize(_sample(), base_url="http://localhost:1/v1")


def test_summarize_raises_on_unexpected_payload(monkeypatch):
    def fake_urlopen(request, timeout):
        return FakeResponse(json.dumps({"unexpected": True}).encode("utf-8"))

    monkeypatch.setattr(llm.urllib.request, "urlopen", fake_urlopen)
    with pytest.raises(RuntimeError, match="did not include choices"):
        llm.summarize(_sample())
