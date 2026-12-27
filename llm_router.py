"""Multi-provider, multi-key LLM router with automatic fallback to a free LLM."""

from __future__ import annotations

import json
import re
import urllib.error
import urllib.request
from typing import Any

from config import Settings


def _http_post_json(url: str, payload: dict[str, Any], headers: dict[str, str], timeout: int) -> dict[str, Any]:
    data = json.dumps(payload).encode("utf-8")
    req = urllib.request.Request(url, data=data, headers={"Content-Type": "application/json", **headers}, method="POST")
    with urllib.request.urlopen(req, timeout=timeout) as resp:
        return json.loads(resp.read().decode("utf-8"))


def _extract_json(text: str) -> Any:
    """Extract JSON object or array from an LLM response string."""
    cleaned = text.strip()
    fence = re.search(r"```(?:json)?\s*([\s\S]*?)```", cleaned, flags=re.IGNORECASE)
    if fence:
        cleaned = fence.group(1).strip()
    try:
        return json.loads(cleaned)
    except json.JSONDecodeError:
        for opener, closer in (("{", "}"), ("[", "]")):
            start = cleaned.find(opener)
            end = cleaned.rfind(closer)
            if start != -1 and end > start:
                try:
                    return json.loads(cleaned[start : end + 1])
                except json.JSONDecodeError:
                    continue
        raise


class LLMRouter:
    """Cycles through Gemini, Groq, OpenRouter (multiple keys each) and a free LLM endpoint."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings
        self.last_provider = "none"

    def _call_gemini(self, api_key: str, system_prompt: str, user_prompt: str) -> str:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{self.settings.gemini_model}:generateContent?key={api_key}"
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"role": "user", "parts": [{"text": user_prompt}]}],
            "generationConfig": {"temperature": 0.7},
        }
        data = _http_post_json(url, payload, {}, self.settings.request_timeout)
        return data["candidates"][0]["content"]["parts"][0]["text"]

    def _call_openai_compat(self, url: str, api_key: str | None, model: str, system_prompt: str, user_prompt: str, extra_headers: dict[str, str] | None = None) -> str:
        headers: dict[str, str] = {"User-Agent": "video-agent-team/1.0"}
        if api_key:
            headers["Authorization"] = f"Bearer {api_key}"
        if extra_headers:
            headers.update(extra_headers)
        payload: dict[str, Any] = {
            "model": model,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
            "temperature": 0.7,
        }
        data = _http_post_json(url, payload, headers, self.settings.request_timeout)
        return data["choices"][0]["message"]["content"]

    def generate(self, system_prompt: str, user_prompt: str) -> str:
        errors: list[str] = []

        # 1. Gemini (multiple keys)
        for idx, key in enumerate(self.settings.gemini_keys, start=1):
            try:
                text = self._call_gemini(key, system_prompt, user_prompt)
                self.last_provider = f"gemini#{idx}"
                return text
            except Exception as exc:
                errors.append(f"gemini#{idx}: {exc}")

        # 2. Groq (multiple keys)
        for idx, key in enumerate(self.settings.groq_keys, start=1):
            try:
                text = self._call_openai_compat(
                    "https://api.groq.com/openai/v1/chat/completions",
                    key,
                    self.settings.groq_model,
                    system_prompt,
                    user_prompt,
                )
                self.last_provider = f"groq#{idx}"
                return text
            except Exception as exc:
                errors.append(f"groq#{idx}: {exc}")

        # 3. OpenRouter free models (multiple keys)
        for idx, key in enumerate(self.settings.openrouter_keys, start=1):
            try:
                text = self._call_openai_compat(
                    "https://openrouter.ai/api/v1/chat/completions",
                    key,
                    self.settings.openrouter_model,
                    system_prompt,
                    user_prompt,
                    extra_headers={"X-Title": "Video Agent Team"},
                )
                self.last_provider = f"openrouter#{idx}"
                return text
            except Exception as exc:
                errors.append(f"openrouter#{idx}: {exc}")

        # 4. No-key Free LLM fallback (Pollinations OpenAI-compatible)
        if self.settings.free_llm_enabled and self.settings.free_llm_url:
            try:
                text = self._call_openai_compat(
                    self.settings.free_llm_url,
                    None,
                    "openai",
                    system_prompt,
                    user_prompt,
                )
                self.last_provider = "free_llm(pollinations)"
                return text
            except Exception as exc:
                errors.append(f"free_llm: {exc}")

        raise RuntimeError("All LLM providers failed: " + " | ".join(errors))

    def generate_json(self, system_prompt: str, user_prompt: str, fallback: Any) -> Any:
        strict_system = system_prompt + "\nReturn ONLY valid JSON with no extra explanation."
        try:
            raw = self.generate(strict_system, user_prompt)
            return _extract_json(raw)
        except Exception as exc:
            print(f"[LLMRouter] Falling back to built-in template ({exc})")
            self.last_provider = "offline_template"
            return fallback
