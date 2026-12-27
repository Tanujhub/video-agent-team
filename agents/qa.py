"""Agent 6: QA / Verification Agent."""

from __future__ import annotations

import json
import subprocess
from pathlib import Path
from typing import Any


class QAAgent:
    """Verifies the rendered MP4 has valid video/audio streams, duration, and file size."""

    def run(self, video_path: Path, report_path: Path, expected_format: str) -> dict[str, Any]:
        checks: dict[str, Any] = {
            "file_exists": video_path.exists(),
            "file_size_bytes": video_path.stat().st_size if video_path.exists() else 0,
            "has_video": False,
            "has_audio": False,
            "duration_sec": 0.0,
            "resolution": "",
            "expected_format": expected_format,
        }

        if video_path.exists():
            proc = subprocess.run(
                [
                    "ffprobe",
                    "-v",
                    "error",
                    "-print_format",
                    "json",
                    "-show_format",
                    "-show_streams",
                    str(video_path),
                ],
                capture_output=True,
                text=True,
                check=False,
            )
            if proc.returncode == 0 and proc.stdout.strip():
                meta = json.loads(proc.stdout)
                for stream in meta.get("streams", []):
                    if stream.get("codec_type") == "video":
                        checks["has_video"] = True
                        checks["resolution"] = f"{stream.get('width')}x{stream.get('height')}"
                    elif stream.get("codec_type") == "audio":
                        checks["has_audio"] = True
                fmt_dur = meta.get("format", {}).get("duration")
                if fmt_dur:
                    checks["duration_sec"] = round(float(fmt_dur), 2)

        passed = (
            checks["file_exists"]
            and checks["file_size_bytes"] > 10_000
            and checks["has_video"]
            and checks["has_audio"]
            and checks["duration_sec"] >= 2.0
        )
        checks["status"] = "PASS" if passed else "FAIL"

        report_path.parent.mkdir(parents=True, exist_ok=True)
        report_path.write_text(json.dumps(checks, indent=2), encoding="utf-8")
        return checks
