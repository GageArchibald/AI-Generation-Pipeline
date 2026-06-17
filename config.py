"""
config.py — All configuration in one place.
Copy .env.example to .env and fill in your keys.
"""

import os
from dataclasses import dataclass, field
from pathlib import Path
from dotenv import load_dotenv

load_dotenv()


@dataclass
class Config:
    # ── API Keys ──────────────────────────────────────────────────────────────
    pexels_api_key: str = field(default_factory=lambda: os.getenv("PEXELS_API_KEY", ""))
    youtube_client_secrets: str = field(default_factory=lambda: os.getenv("YOUTUBE_CLIENT_SECRETS", "client_secrets.json"))
    tiktok_session_id: str = field(default_factory=lambda: os.getenv("TIKTOK_SESSION_ID", ""))  # optional

    # ── Script Generation (Ollama — free, runs locally) ───────────────────────
    ollama_model: str = "phi3"             # phi3 | mistral | gemma2 | llama3.2
    video_style: str = "reddit_storytime"   # reddit_storytime | facts | horror | motivation
    video_length_seconds: int = 55          # keep under 60s for Shorts/TikTok/Reels
    topics_file: str = "topics.txt"

    # ── Voiceover ─────────────────────────────────────────────────────────────
    tts_engine: str = "edge"                # edge | kokoro | gtts
    tts_voice: str = "en-US-GuyNeural"     # edge voices: en-US-GuyNeural, en-US-JennyNeural
    tts_rate: str = "+10%"                  # speak slightly faster for pacing

    # ── Footage ───────────────────────────────────────────────────────────────
    footage_source: str = "pexels"          # pexels | pixabay | local
    max_clip_duration: int = 6              # seconds per clip
    min_clip_resolution: int = 1080

    # ── Video ─────────────────────────────────────────────────────────────────
    output_resolution: tuple = (1080, 1920) # vertical (width, height) for Shorts/TikTok
    fps: int = 30
    background_music_dir: str = "assets/music"
    background_music_volume: float = 0.08  # very quiet under voice

    # ── Captions ──────────────────────────────────────────────────────────────
    caption_font_size: int = 72
    caption_font_color: str = "white"
    caption_stroke_color: str = "black"
    caption_stroke_width: int = 3
    caption_position: str = "center"        # center | bottom
    whisper_model: str = "base"             # tiny | base | small | medium

    # ── Upload ────────────────────────────────────────────────────────────────
    upload_to_youtube: bool = True
    upload_to_tiktok: bool = False
    youtube_category: str = "22"            # 22 = People & Blogs
    youtube_privacy: str = "public"         # public | unlisted | private

    # ── Scheduling ────────────────────────────────────────────────────────────
    schedule_time: str = "09:00"            # daily upload time (24h, local timezone)

    def validate(self):
        errors = []
        if not self.pexels_api_key and self.footage_source == "pexels":
            errors.append("PEXELS_API_KEY not set in .env (free at pexels.com/api)")
        if self.upload_to_youtube and not Path(self.youtube_client_secrets).exists():
            errors.append(f"YouTube client_secrets.json not found (see README for setup)")
        if errors:
            raise ValueError("Config errors:\n" + "\n".join(f"  • {e}" for e in errors))
        return True
