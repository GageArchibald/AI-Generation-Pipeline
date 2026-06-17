"""
steps/footage.py
Downloads stock video clips from Pexels or Pixabay APIs (both free).
"""

import logging
import random
import time
from pathlib import Path

import requests

log = logging.getLogger(__name__)

PEXELS_BASE = "https://api.pexels.com/videos"
PIXABAY_BASE = "https://pixabay.com/api/videos"


class FootageCollector:
    def __init__(self, cfg):
        self.cfg = cfg

    def collect(self, queries: list[str], clips_dir: Path) -> list[Path]:
        clips_dir.mkdir(parents=True, exist_ok=True)
        collected = []

        for i, query in enumerate(queries):
            log.info(f"  Searching footage for: {query!r}")
            try:
                if self.cfg.footage_source == "pexels":
                    clip = self._fetch_pexels(query, clips_dir / f"clip_{i:02d}.mp4")
                else:
                    clip = self._fetch_pixabay(query, clips_dir / f"clip_{i:02d}.mp4")

                if clip:
                    collected.append(clip)
                    time.sleep(0.5)  # polite rate limiting
            except Exception as e:
                log.warning(f"  Failed to fetch clip for {query!r}: {e}")

        if not collected:
            raise RuntimeError("No footage collected — check API keys and queries")

        return collected

    def _fetch_pexels(self, query: str, output_path: Path) -> Path | None:
        """
        Pexels Video API — free, 200 req/hour.
        Get key at: https://www.pexels.com/api/
        """
        headers = {"Authorization": self.cfg.pexels_api_key}
        params = {
            "query": query,
            "per_page": 10,
            "orientation": "portrait",  # vertical for Shorts/TikTok
            "size": "medium",
        }

        r = requests.get(f"{PEXELS_BASE}/search", headers=headers, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()

        videos = data.get("videos", [])
        if not videos:
            log.warning(f"  No Pexels results for {query!r}")
            return None

        # Pick a random video from top results
        video = random.choice(videos[:5])

        # Find best quality video file under max_clip_duration
        best = None
        for vf in video.get("video_files", []):
            if (
                vf.get("quality") in ("hd", "sd")
                and vf.get("height", 0) >= self.cfg.min_clip_resolution
                and video.get("duration", 999) <= self.cfg.max_clip_duration + 5
            ):
                best = vf
                break

        if not best and video.get("video_files"):
            best = video["video_files"][0]  # fallback to first available

        if not best:
            return None

        return self._download(best["link"], output_path)

    def _fetch_pixabay(self, query: str, output_path: Path) -> Path | None:
        """
        Pixabay Video API — free, no hard rate limit.
        Get key at: https://pixabay.com/api/docs/
        """
        params = {
            "key": self.cfg.pexels_api_key,  # reuse same env var
            "q": query,
            "video_type": "film",
            "per_page": 10,
        }

        r = requests.get(PIXABAY_BASE, params=params, timeout=15)
        r.raise_for_status()
        data = r.json()

        hits = data.get("hits", [])
        if not hits:
            return None

        hit = random.choice(hits[:5])
        videos = hit.get("videos", {})
        # Try large → medium → small
        for size in ("large", "medium", "small"):
            if size in videos:
                return self._download(videos[size]["url"], output_path)

        return None

    def _download(self, url: str, output_path: Path) -> Path:
        log.info(f"  Downloading: {url[:60]}...")
        with requests.get(url, stream=True, timeout=60) as r:
            r.raise_for_status()
            with open(output_path, "wb") as f:
                for chunk in r.iter_content(chunk_size=1024 * 64):
                    f.write(chunk)
        log.info(f"  Saved clip: {output_path.name} ({output_path.stat().st_size // 1024}KB)")
        return output_path
