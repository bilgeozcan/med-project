"""Tests for the provider-aware LLM client."""

from __future__ import annotations

import json

import httpx
import pytest

from medcall_dataset.generation import llm_client as llm_client_module
from medcall_dataset.generation.llm_client import LLMClient


def test_gemini_provider_uses_generate_content_and_parses_json(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gemini mode should call generateContent and feed the raw text to the JSON parser."""

    monkeypatch.setenv("MOCK_LLM", "false")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.setenv("GEMINI_API_KEY", "test-gemini-key")
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    seen: dict[str, object] = {}
    raw_text = json.dumps({"examples": [{"complaint_tr": "Başım ağrıyor."}]}, ensure_ascii=False)

    def handler(request: httpx.Request) -> httpx.Response:
        seen["url"] = str(request.url)
        seen["method"] = request.method
        seen["body"] = json.loads(request.content.decode("utf-8"))
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": raw_text},
                            ]
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs: object) -> httpx.Client:
        return real_client(transport=transport, **kwargs)

    monkeypatch.setattr(llm_client_module.httpx, "Client", client_factory)

    client = LLMClient(model="gemini-2.0-flash", max_tokens=128, temperature=0.2)
    parsed = client.complete_json("Write JSON", system="Keep it short")

    assert parsed == {"examples": [{"complaint_tr": "Başım ağrıyor."}]}
    assert seen["method"] == "POST"
    assert seen["url"] == (
        "https://generativelanguage.googleapis.com/v1beta/models/gemini-2.0-flash:generateContent"
        "?key=test-gemini-key"
    )
    assert seen["body"] == {
        "contents": [{"role": "user", "parts": [{"text": "Write JSON"}]}],
        "generationConfig": {"temperature": 0.2, "maxOutputTokens": 128},
        "systemInstruction": {"parts": [{"text": "Keep it short"}]},
    }


def test_gemini_provider_infers_from_model_prefix(monkeypatch: pytest.MonkeyPatch) -> None:
    """A Gemini-prefixed model should select the Gemini backend even without LLM_PROVIDER."""

    monkeypatch.setenv("MOCK_LLM", "false")
    monkeypatch.delenv("LLM_PROVIDER", raising=False)
    monkeypatch.setenv("GOOGLE_API_KEY", "test-google-key")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)

    captured: dict[str, object] = {}

    def handler(request: httpx.Request) -> httpx.Response:
        captured["path"] = request.url.path
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {"text": "{\"examples\": []}"},
                            ]
                        }
                    }
                ]
            },
        )

    transport = httpx.MockTransport(handler)
    real_client = httpx.Client

    def client_factory(**kwargs: object) -> httpx.Client:
        return real_client(transport=transport, **kwargs)

    monkeypatch.setattr(llm_client_module.httpx, "Client", client_factory)

    client = LLMClient(model="gemini-1.5-pro")
    assert client.complete_json("Return JSON") == {"examples": []}
    assert captured["path"] == "/v1beta/models/gemini-1.5-pro:generateContent"


def test_gemini_provider_requires_a_key(monkeypatch: pytest.MonkeyPatch) -> None:
    """Gemini mode should fail fast with a clear key-missing error."""

    monkeypatch.setenv("MOCK_LLM", "false")
    monkeypatch.setenv("LLM_PROVIDER", "gemini")
    monkeypatch.delenv("GEMINI_API_KEY", raising=False)
    monkeypatch.delenv("GOOGLE_API_KEY", raising=False)

    with pytest.raises(EnvironmentError, match="GEMINI_API_KEY or GOOGLE_API_KEY not set"):
        LLMClient(model="claude-sonnet-4-20250514")
