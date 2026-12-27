"""Agent 1: Planner / Director Agent."""

from __future__ import annotations

from typing import Any

from llm_router import LLMRouter


class PlannerAgent:
    """Breaks a topic into a structured video storyboard."""

    def __init__(self, router: LLMRouter) -> None:
        self.router = router

    def run(self, topic: str, video_format: str, language: str, duration_seconds: int) -> dict[str, Any]:
        scene_count = max(3, min(7, round(duration_seconds / 8)))
        avg_sec = max(4, round(duration_seconds / scene_count))

        fallback = {
            "title": topic,
            "hook": f"{topic} के बारे में सबसे ज़रूरी बात!" if language == "hi" else f"The key thing about {topic}!",
            "format": video_format,
            "language": language,
            "target_duration": duration_seconds,
            "scenes": [
                {
                    "id": i + 1,
                    "purpose": "hook" if i == 0 else ("cta" if i == scene_count - 1 else f"point_{i}"),
                    "duration_sec": avg_sec,
                    "visual_query": f"{topic} cinematic",
                    "beat": f"Key idea {i + 1} for {topic}",
                }
                for i in range(scene_count)
            ],
        }

        system_prompt = (
            "You are an expert short-form and YouTube video director. "
            "Create a tight, high-retention storyboard JSON with keys: "
            "title (string), hook (string), format (string), language (string), "
            "target_duration (int), scenes (list of objects with id, purpose, duration_sec, visual_query, beat). "
            "Use English keywords in visual_query for best stock footage search."
        )
        user_prompt = (
            f"Topic: {topic}\n"
            f"Format: {video_format}\n"
            f"Language: {language}\n"
            f"Target duration: {duration_seconds} seconds\n"
            f"Number of scenes: {scene_count}\n"
            "Make scene 1 a scroll-stopping hook and the final scene a clear call-to-action."
        )
        plan = self.router.generate_json(system_prompt, user_prompt, fallback=fallback)
        if not isinstance(plan, dict) or not plan.get("scenes"):
            return fallback
        plan["provider"] = self.router.last_provider
        return plan
