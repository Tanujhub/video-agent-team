#!/usr/bin/env python3
"""Single-workflow orchestrator for the 6-Agent Video Creation Team."""

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path

from agents import (
    CallerAgent,
    EditorAgent,
    PlannerAgent,
    QAAgent,
    ScriptwriterAgent,
    VisualsAgent,
    VoiceAgent,
)
from config import OUTPUT_DIR, WORK_DIR, Settings
from llm_router import LLMRouter


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="Run the 6-Agent Video Creation Team workflow.")
    parser.add_argument("--topic", required=True, help="Video topic or prompt")
    parser.add_argument("--format", dest="video_format", choices=["9:16", "16:9"], default="9:16")
    parser.add_argument("--language", choices=["hi", "hinglish", "en"], default="hi")
    parser.add_argument("--duration", type=int, default=30, help="Target duration in seconds")
    parser.add_argument("--voice", default="", help="Optional Edge TTS voice override")
    parser.add_argument("--dry-run", action="store_true", help="Skip network TTS and use placeholder audio")
    return parser.parse_args()


def _save_json(path: Path, data: object) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> int:
    args = parse_args()
    settings = Settings.from_env()
    router = LLMRouter(settings)

    WORK_DIR.mkdir(parents=True, exist_ok=True)
    print("=== Video Agent Team: Single Workflow Started ===")
    print(f"Topic: {args.topic} | Format: {args.video_format} | Language: {args.language} | Duration: {args.duration}s")
    print(f"Configured Keys: {settings.summary()}")

    # 1. Planner Agent
    print("\n[1/6] PlannerAgent working...")
    planner = PlannerAgent(router)
    plan = planner.run(args.topic, args.video_format, args.language, args.duration)
    _save_json(WORK_DIR / "01_plan.json", plan)
    print(f"      Scenes planned: {len(plan.get('scenes', []))} (provider: {plan.get('provider', 'template')})")

    # 2. Scriptwriter Agent
    print("[2/6] ScriptwriterAgent working...")
    scriptwriter = ScriptwriterAgent(router)
    script = scriptwriter.run(plan)
    _save_json(WORK_DIR / "02_script.json", script)
    print(f"      Script ready (provider: {script.get('provider', 'template')})")

    # 3. Voice & Captions Agent
    print("[3/6] VoiceAgent working (Edge TTS + SRT)...")
    voice_agent = VoiceAgent()
    voice_items, srt_path = voice_agent.run(
        script=script,
        audio_dir=WORK_DIR / "audio",
        voice_override=args.voice,
        dry_run=args.dry_run,
    )
    print(f"      Audio tracks ready: {len(voice_items)} | Captions: {srt_path.name}")

    # 4. Visuals Agent
    print("[4/6] VisualsAgent working (Pexels multi-key + fallback)...")
    visuals_agent = VisualsAgent(settings)
    visuals = visuals_agent.run(
        script=script,
        voice_items=voice_items,
        video_format=args.video_format,
        assets_dir=WORK_DIR / "assets",
    )
    _save_json(WORK_DIR / "04_visuals.json", visuals)
    print(f"      Visual clips ready: {len(visuals)}")

    # 5. Editor Agent
    print("[5/6] EditorAgent working (FFmpeg render)...")
    editor = EditorAgent()
    final_video = OUTPUT_DIR / "final_video.mp4"
    editor.run(
        visuals=visuals,
        voice_items=voice_items,
        srt_path=srt_path,
        video_format=args.video_format,
        work_dir=WORK_DIR,
        final_output=final_video,
    )
    print(f"      Rendered: {final_video}")

    # 6. QA Agent
    print("[6/6] QAAgent verifying final video...")
    qa = QAAgent()
    qa_report_path = OUTPUT_DIR / "qa_report.json"
    report = qa.run(final_video, qa_report_path, expected_format=args.video_format)
    print(f"      QA Status: {report['status']} | Duration: {report['duration_sec']}s | Res: {report['resolution']}")

    # 7. Optional Free Voice Call Notifier (CallMeBot)
    print("[7/7] CallerAgent checking free CallMeBot voice call...")
    caller = CallerAgent(settings)
    call_result = caller.run(args.topic, report)
    _save_json(WORK_DIR / "07_call.json", call_result)

    return 0 if report["status"] == "PASS" else 1


if __name__ == "__main__":
    sys.exit(main())
