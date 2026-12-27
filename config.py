"""Configuration and multi-key rotation loader for the Video Agent Team."""

from __future__ import annotations

import os
from dataclasses import dataclass, field
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
OUTPUT_DIR = BASE_DIR / "output"
WORK_DIR = OUTPUT_DIR / "work"


def _load_dotenv_if_present() -> None:
    """Load simple KEY=VALUE lines from .env without requiring python-dotenv."""
    env_path = BASE_DIR / ".env"
    if not env_path.exists():
        return
    for raw_line in env_path.read_text(encoding="utf-8").splitlines():
        line = raw_line.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key = key.strip()
        value = value.strip().strip('"').strip("'")
        if key and key not in os.environ:
            os.environ[key] = value


def _split_keys(*env_names: str) -> list[str]:
    """Collect comma/newline-separated API keys from one or more env vars."""
    keys: list[str] = []
    for name in env_names:
        raw = os.environ.get(name, "")
        for part in raw.replace("\n", ",").split(","):
            token = part.strip()
            if token and token not in keys:
                keys.append(token)
    return keys


@dataclass
class Settings:
    gemini_keys: list[str] = field(default_factory=list)
    groq_keys: list[str] = field(default_factory=list)
    openrouter_keys: list[str] = field(default_factory=list)
    pexels_keys: list[str] = field(default_factory=list)
    free_llm_enabled: bool = True
    free_llm_url: str = "https://text.pollinations.ai/openai"
    gemini_model: str = "gemini-2.0-flash"
    groq_model: str = "llama-3.3-70b-versatile"
    openrouter_model: str = "meta-llama/llama-3.3-70b-instruct:free"
    request_timeout: int = 45
    callmebot_user: str = ""
    callmebot_api_key: str = ""
    callmebot_lang: str = "en-US-Standard-B"

    @classmethod
    def from_env(cls) -> "Settings":
        _load_dotenv_if_present()
        free_flag = os.environ.get("FREE_LLM_ENABLED", "true").strip().lower()
        return cls(
            gemini_keys=_split_keys("GEMINI_API_KEYS", "GEMINI_API_KEY", "GEMINI_API_KEY_1", "GEMINI_API_KEY_2", "GEMINI_API_KEY_3"),
            groq_keys=_split_keys("GROQ_API_KEYS", "GROQ_API_KEY", "GROQ_API_KEY_1", "GROQ_API_KEY_2", "GROQ_API_KEY_3"),
            openrouter_keys=_split_keys("OPENROUTER_API_KEYS", "OPENROUTER_API_KEY", "OPENROUTER_API_KEY_1", "OPENROUTER_API_KEY_2"),
            pexels_keys=_split_keys("PEXELS_API_KEYS", "PEXELS_API_KEY", "PEXELS_API_KEY_1", "PEXELS_API_KEY_2"),
            free_llm_enabled=free_flag not in {"0", "false", "no", "off"},
            free_llm_url=os.environ.get("FREE_LLM_URL", "https://text.pollinations.ai/openai").strip(),
            gemini_model=os.environ.get("GEMINI_MODEL", "gemini-2.0-flash").strip(),
            groq_model=os.environ.get("GROQ_MODEL", "llama-3.3-70b-versatile").strip(),
            openrouter_model=os.environ.get("OPENROUTER_MODEL", "meta-llama/llama-3.3-70b-instruct:free").strip(),
            request_timeout=int(os.environ.get("LLM_TIMEOUT", "45")),
            callmebot_user=os.environ.get("CALLMEBOT_USER", "").strip(),
            callmebot_api_key=os.environ.get("CALLMEBOT_API_KEY", "").strip(),
            callmebot_lang=os.environ.get("CALLMEBOT_LANG", "en-US-Standard-B").strip(),
        )

    def summary(self) -> dict[str, object]:
        return {
            "gemini_keys": len(self.gemini_keys),
            "groq_keys": len(self.groq_keys),
            "openrouter_keys": len(self.openrouter_keys),
            "pexels_keys": len(self.pexels_keys),
            "free_llm_enabled": self.free_llm_enabled,
            "callmebot_configured": bool(self.callmebot_user),
        }


DEFAULT_VOICES = {
    "hi": "hi-IN-MadhurNeural",
    "hinglish": "hi-IN-SwaraNeural",
    "en": "en-IN-NeerjaNeural",
}
