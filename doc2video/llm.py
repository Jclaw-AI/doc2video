"""Chat completions through an OpenAI- or Anthropic-compatible API, returning JSON."""

from __future__ import annotations

import json
import re
from typing import Any

import requests

from .config import Settings


class LLMError(RuntimeError):
    pass


class LLMUnavailable(LLMError):
    """No LLM is configured (mock mode or missing key); callers fall back to rule-based logic."""


def _error_detail(response: requests.Response) -> str:
    try:
        payload = response.json()
        error = payload.get("error") or payload
        if isinstance(error, dict):
            return str(error.get("message") or error.get("type") or error)[:300]
        return str(error)[:300]
    except ValueError:
        return response.text.strip()[:300]


def parse_json_text(text: str) -> dict[str, Any]:
    """Parse a JSON object from model output, tolerating ```json fences and surrounding prose."""
    text = (text or "").strip()
    fenced = re.search(r"```(?:json)?\s*(.*?)```", text, re.S)
    if fenced:
        text = fenced.group(1).strip()
    try:
        value = json.loads(text)
    except json.JSONDecodeError:
        start, end = text.find("{"), text.rfind("}")
        if start < 0 or end <= start:
            raise LLMError("model did not return JSON") from None
        try:
            value = json.loads(text[start : end + 1])
        except json.JSONDecodeError as exc:
            raise LLMError("model did not return valid JSON") from exc
    if not isinstance(value, dict):
        raise LLMError("model returned JSON that is not an object")
    return value


def chat_json(
    settings: Settings,
    system: str,
    user: str,
    *,
    temperature: float = 0.3,
    max_tokens: int = 8000,
    timeout: int = 240,
) -> dict[str, Any]:
    provider = settings.llm_provider
    if provider == "mock":
        raise LLMUnavailable("mock mode")
    if provider == "anthropic":
        if not settings.anthropic_api_key:
            raise LLMUnavailable("ANTHROPIC_API_KEY is not set")
        response = requests.post(
            settings.anthropic_base_url.rstrip("/") + "/v1/messages",
            headers={
                "x-api-key": settings.anthropic_api_key,
                "anthropic-version": "2023-06-01",
                "content-type": "application/json",
            },
            json={
                "model": settings.llm_model,
                "max_tokens": max_tokens,
                "temperature": temperature,
                "system": system + "\nReturn only one JSON object, no Markdown.",
                "messages": [{"role": "user", "content": user}],
            },
            timeout=timeout,
        )
        if not response.ok:
            raise LLMError(f"LLM request failed (HTTP {response.status_code}): {_error_detail(response)}")
        blocks = response.json().get("content") or []
        text = "".join(b.get("text", "") for b in blocks if isinstance(b, dict) and b.get("type") == "text")
        return parse_json_text(text)
    if provider != "openai":
        raise LLMError(f"unknown LLM provider: {provider}")
    if not settings.openai_api_key:
        raise LLMUnavailable("OPENAI_API_KEY is not set")
    response = requests.post(
        settings.openai_base_url.rstrip("/") + "/chat/completions",
        headers={"Authorization": f"Bearer {settings.openai_api_key}", "Content-Type": "application/json"},
        json={
            "model": settings.llm_model,
            "messages": [{"role": "system", "content": system}, {"role": "user", "content": user}],
            "response_format": {"type": "json_object"},
            "temperature": temperature,
            "max_tokens": max_tokens,
        },
        timeout=timeout,
    )
    if not response.ok:
        raise LLMError(f"LLM request failed (HTTP {response.status_code}): {_error_detail(response)}")
    try:
        content = response.json()["choices"][0]["message"]["content"]
    except (KeyError, IndexError, TypeError, ValueError) as exc:
        raise LLMError("unexpected LLM response shape") from exc
    return parse_json_text(content)
