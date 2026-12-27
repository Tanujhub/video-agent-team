"""Agent 4: Voice & Captions Agent (100% free Edge TTS)."""

from __future__ import annotations

import asyncio
import json
import subprocess
from pathlib import Path
from typing import Any

from config import DEFAULT_VOICES


def probe_duration(media_path: Path) -> float:
    cmd = [
        "ffprobe",
        "-v",
        "error",
        "-show_entries",
        "format=duration",
        "-of",
        "default=noprint_wrappers=1:nokey=1",
        str(media_path),
    ]
    proc = subprocess.run(cmd, capture_output=True, text=True, check=False)
    if proc.returncode == 0 and proc.stdout.strip():
        try:
            return max(0.5, float(proc.stdout.strip()))
        except ValueError:
            pass
    return 0.0


def _format_srt_time(seconds: float) -> str:
    ms = int(round(seconds * 1000))
    hrs, ms = divmod(ms, 3_600_000)
    mins, ms = divmod(ms, 60_000)
    secs, ms = divmod(ms, 1000)
    return f"{hrs:02d}:{mins:02d}:{secs:02d},{ms:03d}"


class VoiceAgent:
    """Generates free neural voiceovers with Edge TTS and builds SRT captions."""

    async def _tts_async(self, text: str, voice: str, out_mp3: Path) -> None:
        import edge_tts  # type: ignore

        communicate = edge_tts.Communicate(text, voice=voice)
        await communicate.save(str(out_mp3))

    def _create_silent_audio(self, out_mp3: Path, duration: float) -> None:
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            "anullsrc=r=44100:cl=stereo",
            "-t",
            f"{duration:.2f}",
            "-c:a",
            "libmp3lame",
            "-b:a",
            "128k",
            str(out_mp3),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def run(self, script: dict[str, Any], audio_dir: Path, voice_override: str = "", dry_run: bool = False) -> tuple[list[dict[str, Any]], Path]:
        audio_dir.mkdir(parents=True, exist_ok=True)
        language = str(script.get("language", "hi"))
        voice = voice_override.strip() or DEFAULT_VOICES.get(language, DEFAULT_VOICES["hi"])

        items: list[dict[str, Any]] = []
        srt_lines: list[str] = []
        cursor = 0.0

        for idx, scene in enumerate(script.get("scenes", []), start=1):
            scene_id = scene.get("id", idx)
            narration = str(scene.get("narration", "")).strip() or f"Scene {scene_id}"
            fallback_dur = max(3.0, float(scene.get("duration_sec", 6)))
            mp3_path = audio_dir / f"scene_{scene_id:02d}.mp3"

            tts_used = False
            if not dry_run:
                try:
                    asyncio.run(self._tts_async(narration, voice, mp3_path))
                    tts_used = mp3_path.exists() and mp3_path.stat().st_size > 1000
                except Exception as exc:
                    print(f"[VoiceAgent] Edge TTS unavailable ({exc}), using silent placeholder.")

            if not tts_used:
                self._create_silent_audio(mp3_path, fallback_dur)

            duration = probe_duration(mp3_path) or fallback_dur
            caption = str(scene.get("on_screen_text", "")).strip() or narration

            start_ts = _format_srt_time(cursor)
            end_ts = _format_srt_time(cursor + duration)
            srt_lines.append(f"{idx}\n{start_ts} --> {end_ts}\n{caption}\n")
            cursor += duration

            items.append(
                {
                    "id": scene_id,
                    "audio_path": str(mp3_path),
                    "duration_sec": round(duration, 2),
                    "voice": voice if tts_used else "silent_placeholder",
                    "caption": caption,
                }
            )

        srt_path = audio_dir / "captions.srt"
        srt_path.write_text("\n".join(srt_lines), encoding="utf-8")
        (audio_dir / "voice_manifest.json").write_text(json.dumps(items, ensure_ascii=False, indent=2), encoding="utf-8")
        return items, srt_path
