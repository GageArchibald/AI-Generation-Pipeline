"""
steps/captions.py
Transcribes voiceover with OpenAI Whisper (runs 100% locally, free).
Outputs an SRT file for burning into video.
"""

import logging
from pathlib import Path

log = logging.getLogger(__name__)


class CaptionGenerator:
    def __init__(self, cfg):
        self.cfg = cfg
        self._model = None

    def _load_model(self):
        if self._model is None:
            import whisper
            log.info(f"  Loading Whisper model '{self.cfg.whisper_model}'...")
            self._model = whisper.load_model(self.cfg.whisper_model)
        return self._model

    def transcribe(self, audio_path: Path, srt_path: Path) -> Path:
        model = self._load_model()

        log.info(f"  Transcribing {audio_path.name}...")
        result = model.transcribe(
            str(audio_path),
            word_timestamps=True,
            language="en",
        )

        srt_content = self._to_srt(result["segments"])
        srt_path.write_text(srt_content, encoding="utf-8")
        log.info(f"  SRT saved: {srt_path}")
        return srt_path

    def _to_srt(self, segments: list) -> str:
        """Convert Whisper segments to SRT format with short caption bursts."""
        lines = []
        index = 1

        for seg in segments:
            words = seg.get("words", [])
            if not words:
                # Fallback: whole segment as one caption
                lines.append(self._srt_entry(index, seg["start"], seg["end"], seg["text"].strip()))
                index += 1
                continue

            # Group words into ~4-word chunks for punchy captions
            chunk = []
            chunk_start = None

            for word_info in words:
                word = word_info.get("word", "").strip()
                start = word_info.get("start", 0)
                end = word_info.get("end", 0)

                if not chunk_start:
                    chunk_start = start

                chunk.append(word)

                if len(chunk) >= 4:
                    lines.append(self._srt_entry(index, chunk_start, end, " ".join(chunk)))
                    index += 1
                    chunk = []
                    chunk_start = None

            if chunk:
                lines.append(self._srt_entry(index, chunk_start, words[-1]["end"], " ".join(chunk)))
                index += 1

        return "\n\n".join(lines)

    @staticmethod
    def _srt_entry(index: int, start: float, end: float, text: str) -> str:
        def fmt(t):
            h = int(t // 3600)
            m = int((t % 3600) // 60)
            s = int(t % 60)
            ms = int((t % 1) * 1000)
            return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"

        return f"{index}\n{fmt(start)} --> {fmt(end)}\n{text.upper()}"
