"""Agent 3: Visuals / Asset Agent (Pexels multi-key + procedural FFmpeg fallback)."""

from __future__ import annotations

import json
import subprocess
import urllib.parse
import urllib.request
from pathlib import Path
from typing import Any

from config import Settings

PALETTES = [
    ("0x0f172a", "0x1d4ed8"),
    ("0x111827", "0x7c3aed"),
    ("0x042f2e", "0x0d9488"),
    ("0x1f2937", "0xe11d48"),
    ("0x172554", "0x0284c7"),
    ("0x1c1917", "0xd97706"),
]


class VisualsAgent:
    """Fetches stock clips from Pexels (rotating multiple keys) or generates motion backgrounds."""

    def __init__(self, settings: Settings) -> None:
        self.settings = settings

    def _resolution(self, video_format: str) -> tuple[int, int]:
        return (1080, 1920) if video_format == "9:16" else (1920, 1080)

    def _download_pexels_video(self, query: str, dest: Path, orientation: str) -> bool:
        if not self.settings.pexels_keys:
            return False

        encoded = urllib.parse.quote(query)
        url = f"https://api.pexels.com/videos/search?query={encoded}&per_page=3&orientation={orientation}"
        for idx, api_key in enumerate(self.settings.pexels_keys, start=1):
            try:
                req = urllib.request.Request(
                    url,
                    headers={"Authorization": api_key, "User-Agent": "video-agent-team/1.0"},
                )
                with urllib.request.urlopen(req, timeout=30) as resp:
                    data = json.loads(resp.read().decode("utf-8"))
                videos = data.get("videos", [])
                if not videos:
                    continue
                files = sorted(
                    videos[0].get("video_files", []),
                    key=lambda f: abs(int(f.get("height", 0)) - 1080),
                )
                if not files or not files[0].get("link"):
                    continue
                dl_url = files[0]["link"]
                urllib.request.urlretrieve(dl_url, dest)
                if dest.exists() and dest.stat().st_size > 10_000:
                    print(f"[VisualsAgent] Downloaded Pexels clip via key#{idx}: {query}")
                    return True
            except Exception as exc:
                print(f"[VisualsAgent] Pexels key#{idx} failed for '{query}': {exc}")
        return False

    def _generate_fallback_clip(self, dest: Path, width: int, height: int, duration: float, scene_idx: int) -> None:
        base_color, accent_color = PALETTES[(scene_idx - 1) % len(PALETTES)]
        cmd = [
            "ffmpeg",
            "-y",
            "-f",
            "lavfi",
            "-i",
            f"color=c={base_color}:s={width}x{height}:d={duration:.2f}:r=30",
            "-vf",
            (
                f"drawbox=x='mod(t*40,{width})-{width//3}':y={int(height*0.18)}:w={width//2}:h={height//3}"
                f":color={accent_color}@0.35:t=fill,"
                f"drawbox=x={width//6}:y={int(height*0.62)}:w={int(width*0.66)}:h={height//5}"
                f":color={accent_color}@0.22:t=fill"
            ),
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            "-t",
            f"{duration:.2f}",
            str(dest),
        ]
        subprocess.run(cmd, check=True, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)

    def run(self, script: dict[str, Any], voice_items: list[dict[str, Any]], video_format: str, assets_dir: Path) -> list[dict[str, Any]]:
        assets_dir.mkdir(parents=True, exist_ok=True)
        width, height = self._resolution(video_format)
        orientation = "portrait" if video_format == "9:16" else "landscape"
        duration_map = {item["id"]: float(item["duration_sec"]) for item in voice_items}

        results: list[dict[str, Any]] = []
        for idx, scene in enumerate(script.get("scenes", []), start=1):
            scene_id = scene.get("id", idx)
            query = str(scene.get("visual_query", "abstract technology"))
            duration = max(2.0, duration_map.get(scene_id, float(scene.get("duration_sec", 6))))
            clip_path = assets_dir / f"scene_{scene_id:02d}_raw.mp4"

            source = "pexels"
            if not self._download_pexels_video(query, clip_path, orientation):
                source = "procedural_bg"
                self._generate_fallback_clip(clip_path, width, height, duration, idx)
                print(f"[VisualsAgent] Generated clean fallback background for scene {scene_id}")

            results.append(
                {
                    "id": scene_id,
                    "path": str(clip_path),
                    "source": source,
                    "query": query,
                    "duration_sec": duration,
                }
            )
        return results
