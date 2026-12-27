"""Optional Agent 7: Free Voice Call Notifier via CallMeBot (Telegram Voice Call)."""

from __future__ import annotations

import urllib.parse
import urllib.request
from typing import Any

from config import Settings


class CallerAgent:
    """Rings your phone via CallMeBot's free Telegram Voice Call API when a video finishes."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def run(self, topic: str, qa_report: dict[str, Any]) -> dict[str, Any]:
        user = self.settings.callmebot_user
        if not user:
            print("[CallerAgent] Skipped (CALLMEBOT_USER not set in secrets/env).")
            return {"status": "SKIPPED", "reason": "CALLMEBOT_USER not configured"}

        status = qa_report.get("status", "UNKNOWN")
        duration = qa_report.get("duration_sec", 0)
        message = (
            f"Namaste! Aapka video {topic} ready ho gaya hai. "
            f"Status {status}. Duration {duration} seconds. GitHub Artifacts se download kar lein."
        )

        params = {
            "source": "web",
            "user": user,
            "text": message,
            "lang": self.settings.callmebot_lang,
            "rpt": "2",
        }
        if self.settings.callmebot_api_key:
            params["apikey"] = self.settings.callmebot_api_key

        url = "https://api.callmebot.com/start.php?" + urllib.parse.urlencode(params)
        try:
            req = urllib.request.Request(url, headers={"User-Agent": "video-agent-team/1.0"})
            with urllib.request.urlopen(req, timeout=30) as resp:
                body = resp.read().decode("utf-8", errors="ignore")[:300]
            print(f"[CallerAgent] Call triggered to {user} (HTTP {resp.status})")
            return {"status": "TRIGGERED", "user": user, "response_preview": body}
        except Exception as exc:
            print(f"[CallerAgent] Call failed (non-fatal): {exc}")
            return {"status": "FAILED", "error": str(exc)}
