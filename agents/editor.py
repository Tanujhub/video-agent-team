"""Agent 5: Editor / Render Agent (FFmpeg)."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any


class EditorAgent:
    """Combines scene clips, voiceovers, and subtitles into final_video.mp4."""

    def _resolution(self, video_format: str) -> tuple[int, int]:
        return (1080, 1920) if video_format == "9:16" else (1920, 1080)

    def _render_scene(self, clip_path: Path, audio_path: Path, out_path: Path, width: int, height: int, duration: float) -> None:
        vf = (
            f"scale={width}:{height}:force_original_aspect_ratio=increase,"
            f"crop={width}:{height},fps=30,format=yuv420p"
        )
        cmd = [
            "ffmpeg",
            "-y",
            "-stream_loop",
            "-1",
            "-i",
            str(clip_path),
            "-i",
            str(audio_path),
            "-map",
            "0:v:0",
            "-map",
            "1:a:0",
            "-vf",
            vf,
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "aac",
            "-b:a",
            "128k",
            "-ar",
            "44100",
            "-ac",
            "2",
            "-t",
            f"{duration:.2f}",
            "-shortest",
            str(out_path),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def run(
        self,
        visuals: list[dict[str, Any]],
        voice_items: list[dict[str, Any]],
        srt_path: Path,
        video_format: str,
        work_dir: Path,
        final_output: Path,
    ) -> Path:
        width, height = self._resolution(video_format)
        scenes_dir = work_dir / "rendered_scenes"
        scenes_dir.mkdir(parents=True, exist_ok=True)

        voice_map = {v["id"]: v for v in voice_items}
        concat_entries: list[str] = []

        for vis in visuals:
            scene_id = vis["id"]
            voice = voice_map[scene_id]
            out_scene = scenes_dir / f"scene_{scene_id:02d}.mp4"
            self._render_scene(
                clip_path=Path(vis["path"]),
                audio_path=Path(voice["audio_path"]),
                out_path=out_scene,
                width=width,
                height=height,
                duration=float(voice["duration_sec"]),
            )
            concat_entries.append(f"file '{out_scene.resolve()}'")

        concat_file = work_dir / "concat.txt"
        concat_file.write_text("\n".join(concat_entries) + "\n", encoding="utf-8")

        merged_path = work_dir / "merged_no_subs.mp4"
        subprocess.run(
            [
                "ffmpeg",
                "-y",
                "-f",
                "concat",
                "-safe",
                "0",
                "-i",
                str(concat_file),
                "-c",
                "copy",
                str(merged_path),
            ],
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

        # Try burning subtitles cleanly; if libass/font is missing, copy video + keep SRT alongside.
        final_output.parent.mkdir(parents=True, exist_ok=True)
        escaped_srt = str(srt_path.resolve()).replace("\\", "/").replace(":", "\\:")
        sub_cmd = [
            "ffmpeg",
            "-y",
            "-i",
            str(merged_path),
            "-vf",
            f"subtitles='{escaped_srt}':force_style='FontSize=18,PrimaryColour=&H00FFFFFF,OutlineColour=&H00000000,Outline=2,Alignment=2,MarginV=80'",
            "-c:v",
            "libx264",
            "-preset",
            "veryfast",
            "-crf",
            "23",
            "-c:a",
            "copy",
            str(final_output),
        ]
        sub_proc = subprocess.run(sub_cmd, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, check=False)
        if sub_proc.returncode != 0 or not final_output.exists() or final_output.stat().st_size == 0:
            print("[EditorAgent] Subtitle burn-in skipped (FFmpeg libass unavailable); outputting clean video + captions.srt.")
            subprocess.run(
                ["ffmpeg", "-y", "-i", str(merged_path), "-c", "copy", str(final_output)],
                check=True,
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )

        return final_output
