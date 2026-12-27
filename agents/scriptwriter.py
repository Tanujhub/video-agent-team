"""Agent 2: Scriptwriter Agent."""

from __future__ import annotations

from typing import Any

from llm_router import LLMRouter


class ScriptwriterAgent:
    """Writes punchy scene-by-scene narration and short on-screen captions."""

    def __init__(self, router: LLMRouter) -> None:
        self.router = router

    def run(self, plan: dict[str, Any]) -> dict[str, Any]:
        language = str(plan.get("language", "hi"))
        topic = str(plan.get("title", "Video"))
        scenes = plan.get("scenes", [])

        fallback_scenes = []
        for idx, scene in enumerate(scenes, start=1):
            if language == "hi":
                if idx == 1:
                    narration = f"क्या आप जानते हैं {topic} आपके काम को कितना आसान बना सकता है?"
                elif idx == len(scenes):
                    narration = f"अगर यह वीडियो पसंद आया तो लाइक और फॉलो ज़रूर करें।"
                else:
                    narration = f"{topic} का पॉइंट नंबर {idx}: लगातार और स्मार्ट तरीके से आगे बढ़ें।"
            elif language == "hinglish":
                if idx == 1:
                    narration = f"Kya aap jaante hain {topic} aapke liye kitna powerful ho sakta hai?"
                elif idx == len(scenes):
                    narration = "Agar yeh useful laga toh like aur follow zaroor karein!"
                else:
                    narration = f"{topic} ka point {idx}: smart workflow aur consistency sabse zaroori hai."
            else:
                if idx == 1:
                    narration = f"Here is the one thing about {topic} most people miss."
                elif idx == len(scenes):
                    narration = "Follow for more practical breakdowns like this."
                else:
                    narration = f"Point {idx}: focus on clear systems to get better results with {topic}."
            fallback_scenes.append(
                {
                    "id": scene.get("id", idx),
                    "narration": narration,
                    "on_screen_text": narration[:42],
                    "visual_query": scene.get("visual_query", f"{topic} technology"),
                    "duration_sec": int(scene.get("duration_sec", 6)),
                }
            )

        fallback = {"title": topic, "language": language, "scenes": fallback_scenes}

        lang_rule = {
            "hi": "Write narration and on_screen_text in natural Hindi (Devanagari script). Keep sentences short and spoken-friendly.",
            "hinglish": "Write narration and on_screen_text in natural Hinglish (Roman script, Hindi + English mix).",
            "en": "Write narration and on_screen_text in crisp, engaging English.",
        }.get(language, "Write narration in clear, natural Hindi.")

        system_prompt = (
            "You are a viral video scriptwriter. "
            f"{lang_rule} "
            "Return JSON with keys: title (string), language (string), "
            "scenes (list of objects with id, narration, on_screen_text, visual_query, duration_sec). "
            "Keep visual_query in concise English stock-footage keywords (2-4 words)."
        )
        user_prompt = f"Storyboard plan:\n{plan}"
        script = self.router.generate_json(system_prompt, user_prompt, fallback=fallback)
        if not isinstance(script, dict) or not script.get("scenes"):
            return fallback
        script["provider"] = self.router.last_provider
        return script
