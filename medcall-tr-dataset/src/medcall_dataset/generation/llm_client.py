"""LLM client with deterministic mock mode plus real Gemini/OpenAI-compatible providers."""

from __future__ import annotations

import json
import logging
import os
import re
import time
from pathlib import Path
from typing import Any

import httpx
from dotenv import load_dotenv
from openai import OpenAI

logger = logging.getLogger(__name__)

PROJECT_ROOT = Path(__file__).resolve().parents[3]
WORKSPACE_ROOT = PROJECT_ROOT.parent
load_dotenv(PROJECT_ROOT / ".env")
load_dotenv(WORKSPACE_ROOT / ".env", override=True)

GEMINI_BASE_URL = "https://generativelanguage.googleapis.com/v1beta"
OPENROUTER_BASE_URL = "https://openrouter.ai/api/v1"
GROQ_BASE_URL = "https://api.groq.com/openai/v1"
CEREBRAS_BASE_URL = "https://api.cerebras.ai/v1"
RETRYABLE_GEMINI_STATUS_CODES = {429, 500, 502, 503, 504}
RETRYABLE_HTTP_STATUS_CODES = {429, 500, 502, 503, 504}
SUPPORTED_PROVIDERS = (
    "gemini",
    "openai",
    "openrouter",
    "groq",
    "cerebras",
    "ollama",
    "mock",
)
DEFAULT_MODELS = {
    "gemini": "gemini-2.5-flash",
    "openai": "gpt-4.1-mini",
    "openrouter": "openai/gpt-4.1-mini",
    "groq": "openai/gpt-oss-120b",
    "cerebras": "gpt-oss-120b",
    "ollama": "llama3.1:8b",
    "mock": "mock-json",
}
MODEL_ENV_BY_PROVIDER = {
    "gemini": "GEMINI_MODEL",
    "openai": "OPENAI_MODEL",
    "openrouter": "OPENROUTER_MODEL",
    "groq": "GROQ_MODEL",
    "cerebras": "CEREBRAS_MODEL",
    "ollama": "OLLAMA_MODEL",
}
API_KEY_ENV_BY_PROVIDER = {
    "gemini": ("GEMINI_API_KEY", "GOOGLE_API_KEY"),
    "openai": ("OPENAI_API_KEY",),
    "openrouter": ("OPENROUTER_API_KEY", "OPENROUTER_API_KEY_FREE"),
    "groq": ("GROQ_API_KEY", "GROQ_API_KEY_FREE"),
    "cerebras": ("CEREBRAS_API_KEY", "CEREBRAS"),
}
OPENAI_COMPATIBLE_BASE_URLS = {
    "openai": None,
    "openrouter": OPENROUTER_BASE_URL,
    "groq": GROQ_BASE_URL,
    "cerebras": CEREBRAS_BASE_URL,
}


def resolve_provider(model: str | None = None, provider: str | None = None) -> str:
    """Resolve the active provider from explicit args, env, or model naming."""

    requested = (provider or os.getenv("LLM_PROVIDER", "")).strip().lower()
    if requested in SUPPORTED_PROVIDERS:
        return requested

    model_lower = str(model or "").strip().lower()
    if model_lower.startswith("gemini"):
        return "gemini"
    if model_lower.startswith(("gpt", "o1", "o3", "o4")):
        return "openai"
    if model_lower.startswith(("llama", "qwen", "mistral", "phi")):
        return "ollama"
    if "/" in model_lower and model_lower.startswith(("openai/", "anthropic/", "google/", "meta-llama/")):
        return "openrouter"
    return "gemini"


def resolve_model(provider: str, model: str | None = None) -> str:
    """Resolve the active model from args, env overrides, or provider defaults."""

    explicit_model = str(model or "").strip()
    if explicit_model:
        return explicit_model

    env_model = str(os.getenv("LLM_MODEL", "")).strip()
    if env_model:
        return env_model

    provider_model_env = MODEL_ENV_BY_PROVIDER.get(provider)
    if provider_model_env:
        provider_model = str(os.getenv(provider_model_env, "")).strip()
        if provider_model:
            return provider_model

    return DEFAULT_MODELS.get(provider, DEFAULT_MODELS["gemini"])


def get_provider_api_key(provider: str) -> str | None:
    """Return the first configured API key for a provider."""

    for env_name in API_KEY_ENV_BY_PROVIDER.get(provider, ()):
        value = str(os.getenv(env_name, "")).strip()
        if value:
            return value
    return None


def has_provider_key(provider: str) -> bool:
    """Return whether a provider is configured well enough for live requests."""

    if provider in {"ollama", "mock"}:
        return True
    return get_provider_api_key(provider) is not None


class LLMClient:
    """Thin wrapper around Gemini, OpenAI-compatible APIs, and Ollama."""

    def __init__(
        self,
        model: str | None = None,
        max_tokens: int = 1200,
        temperature: float = 0.4,
        max_retries: int = 5,
        retry_delay: float = 5.0,
        mock: bool = False,
        provider: str | None = None,
    ) -> None:
        self.mock = mock or os.getenv("MOCK_LLM", "false").lower() == "true"
        self.provider = resolve_provider(model=model, provider=provider)
        self.model = resolve_model(self.provider, model)
        self.max_tokens = max_tokens
        self.temperature = temperature
        self.max_retries = max_retries
        self.retry_delay = retry_delay

        if not self.mock:
            if self.provider == "gemini":
                api_key = get_provider_api_key("gemini")
                if not api_key:
                    raise EnvironmentError("GEMINI_API_KEY or GOOGLE_API_KEY not set.")
                self._gemini_api_key = api_key
                self._gemini_client = httpx.Client(base_url=GEMINI_BASE_URL)
            elif self.provider in OPENAI_COMPATIBLE_BASE_URLS:
                api_key = get_provider_api_key(self.provider)
                if not api_key:
                    env_names = ", ".join(API_KEY_ENV_BY_PROVIDER.get(self.provider, ()))
                    raise EnvironmentError(f"{env_names} not set.")
                client_kwargs: dict[str, Any] = {"api_key": api_key}
                base_url = OPENAI_COMPATIBLE_BASE_URLS[self.provider]
                if base_url:
                    client_kwargs["base_url"] = base_url
                if self.provider == "openrouter":
                    client_kwargs["default_headers"] = {
                        "HTTP-Referer": os.getenv("OPENROUTER_SITE_URL", "https://medcall-tr.local"),
                        "X-Title": os.getenv("OPENROUTER_APP_NAME", "MedCall-TR"),
                    }
                self._openai_client = OpenAI(**client_kwargs)
            elif self.provider == "ollama":
                base_url = os.getenv("OLLAMA_BASE_URL", "http://localhost:11434")
                self._ollama_client = httpx.Client(base_url=base_url)
            else:
                raise ValueError(f"Unknown provider: {self.provider!r}")

    def chat(self, messages: list[dict[str, str]]) -> str:
        """Send a multi-turn chat request."""
        if self.mock:
            prompt = messages[-1]["content"] if messages else ""
            return self._mock_response(prompt)

        if self.provider == "gemini":
            return self._chat_gemini(messages)
        if self.provider in OPENAI_COMPATIBLE_BASE_URLS:
            return self._chat_openai_compatible(messages)
        if self.provider == "ollama":
            return self._chat_ollama(messages)
        raise ValueError(f"Unknown provider: {self.provider!r}")

    def complete(self, prompt: str, system: str | None = None) -> str:
        """Send a single-turn completion request."""
        messages = []
        if system:
            messages.append({"role": "system", "content": system})
        messages.append({"role": "user", "content": prompt})
        return self.chat(messages)

    def complete_json(self, prompt: str, system: str | None = None) -> dict | list:
        """Send a completion request and parse the JSON response."""
        raw = self.complete(prompt, system=system)
        return self._extract_json(raw)

    def _chat_openai_compatible(self, messages: list[dict[str, str]]) -> str:
        formatted = [{"role": m["role"], "content": m["content"]} for m in messages]
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._openai_client.chat.completions.create(
                    model=self.model,
                    messages=formatted,  # type: ignore[arg-type]
                    max_tokens=self.max_tokens,
                    temperature=self.temperature,
                )
                return response.choices[0].message.content or ""
            except Exception:
                if attempt == self.max_retries:
                    raise
                time.sleep(self.retry_delay)
        return ""

    def _chat_ollama(self, messages: list[dict[str, str]]) -> str:
        payload = {
            "model": self.model,
            "messages": messages,
            "stream": False,
            "options": {"temperature": self.temperature},
        }
        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._ollama_client.post("/api/chat", json=payload)
                response.raise_for_status()
                return (response.json().get("message") or {}).get("content", "")
            except Exception:
                if attempt == self.max_retries:
                    raise
                time.sleep(self.retry_delay)
        return ""

    def _chat_gemini(self, messages: list[dict[str, str]]) -> str:
        system_instruction = None
        contents = []
        for msg in messages:
            role = msg["role"].lower()
            content = msg["content"]
            if role == "system":
                system_instruction = {"parts": [{"text": content}]}
            else:
                gemini_role = "model" if role == "assistant" else "user"
                contents.append({"role": gemini_role, "parts": [{"text": content}]})

        payload = {
            "contents": contents,
            "generationConfig": {"temperature": self.temperature, "maxOutputTokens": self.max_tokens},
        }
        if system_instruction:
            payload["systemInstruction"] = system_instruction

        for attempt in range(1, self.max_retries + 1):
            try:
                response = self._gemini_client.post(
                    f"/models/{self.model}:generateContent",
                    params={"key": self._gemini_api_key},
                    json=payload,
                    timeout=60.0,
                )
                if response.status_code == 429:
                    # Exponential backoff for rate limiting: 5s, 15s, 45s ...
                    wait = self.retry_delay * (3 ** (attempt - 1))
                    logger.warning("Rate limited (429), waiting %.0fs before retry %d/%d", wait, attempt, self.max_retries)
                    time.sleep(wait)
                    if attempt == self.max_retries:
                        response.raise_for_status()
                    continue
                response.raise_for_status()
                return self._extract_gemini_text(response.json())
            except Exception as exc:
                if "429" in str(exc) or "Too Many Requests" in str(exc):
                    wait = self.retry_delay * (3 ** (attempt - 1))
                    logger.warning("Rate limited, waiting %.0fs before retry %d/%d", wait, attempt, self.max_retries)
                    time.sleep(wait)
                    if attempt == self.max_retries:
                        raise
                    continue
                if attempt == self.max_retries:
                    raise
                time.sleep(self.retry_delay)
        return ""

    @staticmethod
    def _extract_json(text: str) -> dict | list:
        cleaned = re.sub(r"```(?:json)?\s*", "", text).replace("```", "").strip()
        try:
            return json.loads(cleaned)
        except json.JSONDecodeError:
            match = re.search(r"(\{.*\}|\[.*\])", cleaned, re.DOTALL)
            if match:
                try:
                    return json.loads(match.group(1))
                except json.JSONDecodeError:
                    pass
            raise ValueError(f"Could not parse JSON: {text[:200]}")

    @staticmethod
    def _extract_gemini_text(payload: dict[str, Any]) -> str:
        candidates = payload.get("candidates") or []
        if not candidates:
            raise ValueError(f"No candidates: {payload}")
        parts = candidates[0].get("content", {}).get("parts") or []
        return "".join(str(p.get("text", "")) for p in parts).strip()

    @staticmethod
    def _mock_response(prompt: str) -> str:
        import hashlib
        _MOCK_POOL = [
            {
                "complaint_tr": "Başım çok ağrıyor, mide bulantısı da var.",
                "normalized_complaint_tr": "baş ağrısı mide bulantısı",
                "medical_term_tr": "Migren",
                "symptom_terms_tr": ["baş ağrısı", "mide bulantısı"],
                "branch": "Nöroloji",
                "confidence": 0.85,
                "needs_review": False,
                "review_reason": [],
            },
            {
                "complaint_tr": "Karnım yanıyor, yemekten sonra şişkinlik hissediyorum.",
                "normalized_complaint_tr": "karın yanması şişkinlik",
                "medical_term_tr": "Gastrit",
                "symptom_terms_tr": ["karın yanması", "şişkinlik"],
                "branch": "Gastroenteroloji",
                "confidence": 0.80,
                "needs_review": False,
                "review_reason": [],
            },
            {
                "complaint_tr": "Nefes almakta güçlük çekiyorum, öksürük var.",
                "normalized_complaint_tr": "nefes darlığı öksürük",
                "medical_term_tr": "Bronşit",
                "symptom_terms_tr": ["nefes darlığı", "öksürük"],
                "branch": "Göğüs Hastalıkları",
                "confidence": 0.78,
                "needs_review": False,
                "review_reason": [],
            },
            {
                "complaint_tr": "Dizlerimde ağrı ve şişlik var, yürümekte zorlanıyorum.",
                "normalized_complaint_tr": "diz ağrısı şişlik",
                "medical_term_tr": "Osteoartrit",
                "symptom_terms_tr": ["diz ağrısı", "şişlik"],
                "branch": "Ortopedi",
                "confidence": 0.82,
                "needs_review": False,
                "review_reason": [],
            },
            {
                "complaint_tr": "Çarpıntı hissediyorum, göğsümde baskı var.",
                "normalized_complaint_tr": "çarpıntı göğüs baskısı",
                "medical_term_tr": "Aritmi",
                "symptom_terms_tr": ["çarpıntı", "göğüs baskısı"],
                "branch": "Kardiyoloji",
                "confidence": 0.88,
                "needs_review": False,
                "review_reason": [],
            },
        ]
        idx = int(hashlib.md5(prompt.encode()).hexdigest(), 16) % len(_MOCK_POOL)
        return json.dumps({"examples": [_MOCK_POOL[idx]]}, ensure_ascii=False)
