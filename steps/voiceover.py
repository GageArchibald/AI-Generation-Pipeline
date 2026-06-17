"""
steps/voiceover.py
Generates voiceover audio from script text.
Supports: edge-tts (best free), kokoro (local, great quality), gTTS (fallback)
"""

import asyncio
import logging
import subprocess
from pathlib import Path

log = logging.getLogger(__name__)


class VoiceoverGenerator:
    def __init__(self, cfg):
        self.cfg = cfg

    def generate(self, text: str, output_path: Path) -> Path:
        engine = self.cfg.tts_engine
        if engine == "edge":
            return self._edge_tts(text, output_path)
        elif engine == "kokoro":
            return self._kokoro_tts(text, output_path)
        else:
            return self._gtts(text, output_path)

    def _edge_tts(self, text: str, output_path: Path) -> Path:
        """
        Microsoft Edge TTS — free, no API key, excellent quality.
        Voices: en-US-GuyNeural, en-US-JennyNeural, en-GB-RyanNeural
        Run `edge-tts --list-voices` to see all options.
        """
        import edge_tts

        async def _run():
            communicate = edge_tts.Communicate(
                text=text,
                voice=self.cfg.tts_voice,
                rate=self.cfg.tts_rate,
            )
            await communicate.save(str(output_path))

        asyncio.run(_run())
        log.info(f"edge-tts voiceover saved to {output_path}")
        return output_path

    def _kokoro_tts(self, text: str, output_path: Path) -> Path:
        """
        Kokoro TTS — runs locally, no internet needed, very natural.
        Install: pip install kokoro-onnx soundfile
        Voices: af_heart, af_bella, am_adam, am_michael, bf_emma, bm_george
        """
        from kokoro_onnx import Kokoro
        import soundfile as sf
        import numpy as np

        kokoro = Kokoro("kokoro-v1.0.onnx", "voices-v1.0.bin")
        samples, sample_rate = kokoro.create(
            text=text,
            voice="am_michael",
            speed=1.1,
            lang="en-us",
        )
        sf.write(str(output_path), samples, sample_rate)
        log.info(f"Kokoro voiceover saved to {output_path}")
        return output_path

    def _gtts(self, text: str, output_path: Path) -> Path:
        """gTTS — free Google TTS fallback, robotic but functional."""
        from gtts import gTTS
        tts = gTTS(text=text, lang="en", slow=False)
        tts.save(str(output_path))
        log.info(f"gTTS voiceover saved to {output_path}")
        return output_path
