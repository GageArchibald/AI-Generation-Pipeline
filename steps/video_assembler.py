"""
steps/video_assembler.py
Assembles final video using FFmpeg.
- Stitches clips to match audio length
- Burns in captions (styled subtitles)
- Mixes in background music at low volume
- Outputs vertical 1080x1920 (Shorts/TikTok/Reels format)
"""

import logging
import math
import random
import subprocess
import tempfile
from pathlib import Path

log = logging.getLogger(__name__)


class VideoAssembler:
    def __init__(self, cfg):
        self.cfg = cfg
        self._check_ffmpeg()

    def _check_ffmpeg(self):
        result = subprocess.run(["ffmpeg", "-version"], capture_output=True)
        if result.returncode != 0:
            raise RuntimeError("FFmpeg not found. Install with: brew install ffmpeg  or  apt install ffmpeg")

    def assemble(self, clips: list[Path], audio: Path, captions: Path, output: Path) -> Path:
        audio_duration = self._get_duration(audio)
        log.info(f"  Audio duration: {audio_duration:.1f}s")

        # 1. Build clip list that fills audio duration
        clip_list = self._build_clip_sequence(clips, audio_duration)

        # 2. Create concatenated raw video
        with tempfile.TemporaryDirectory() as tmp:
            tmp = Path(tmp)
            raw_video = tmp / "raw.mp4"
            self._concat_clips(clip_list, raw_video, audio_duration)

            # 3. Add audio + music + captions in one FFmpeg pass
            self._final_render(raw_video, audio, captions, output)

        log.info(f"  Final video: {output} ({output.stat().st_size // (1024*1024)}MB)")
        return output

    def _get_duration(self, path: Path) -> float:
        result = subprocess.run(
            ["ffprobe", "-v", "error", "-show_entries", "format=duration",
             "-of", "default=noprint_wrappers=1:nokey=1", str(path)],
            capture_output=True, text=True
        )
        return float(result.stdout.strip())

    def _build_clip_sequence(self, clips: list[Path], target_duration: float) -> list[Path]:
        """Repeat and shuffle clips until we have enough footage."""
        sequence = []
        total = 0.0

        while total < target_duration + 2:  # +2s buffer
            random.shuffle(clips)
            for clip in clips:
                sequence.append(clip)
                total += min(self._get_duration(clip), self.cfg.max_clip_duration)
                if total >= target_duration + 2:
                    break

        return sequence

    def _concat_clips(self, clips: list[Path], output: Path, target_duration: float):
        """
        Concatenate clips, cropping each to max_clip_duration and
        scaling to target resolution. Uses FFmpeg concat filter.
        """
        w, h = self.cfg.output_resolution
        max_dur = self.cfg.max_clip_duration

        # Build complex filter for each clip: trim → scale/crop → setsar
        filter_parts = []
        inputs = []

        for i, clip in enumerate(clips):
            inputs += ["-i", str(clip)]
            # Scale to fill frame, crop to exact size
            filter_parts.append(
                f"[{i}:v]trim=0:{max_dur},setpts=PTS-STARTPTS,"
                f"scale={w}:{h}:force_original_aspect_ratio=increase,"
                f"crop={w}:{h},setsar=1[v{i}]"
            )

        concat_inputs = "".join(f"[v{i}]" for i in range(len(clips)))
        filter_parts.append(f"{concat_inputs}concat=n={len(clips)}:v=1:a=0[outv]")
        filter_complex = ";".join(filter_parts)

        cmd = [
            "ffmpeg", "-y",
            *inputs,
            "-filter_complex", filter_complex,
            "-map", "[outv]",
            "-t", str(target_duration + 1),
            "-r", str(self.cfg.fps),
            "-c:v", "libx264", "-preset", "fast", "-crf", "23",
            str(output)
        ]

        log.info(f"  Concatenating {len(clips)} clips...")
        self._run(cmd)

    def _final_render(self, video: Path, audio: Path, captions: Path, output: Path):
        """
        Final pass: merge video + voiceover + (optional) background music + burned captions.
        """
        w, h = self.cfg.output_resolution

        # Caption style — big, centered, white with black stroke (viral style)
        subtitle_style = (
            f"FontName=Arial,FontSize={self.cfg.caption_font_size},"
            f"PrimaryColour=&HFFFFFF,OutlineColour=&H000000,"
            f"Outline={self.cfg.caption_stroke_width},Bold=1,"
            f"Alignment=2,MarginV={h // 4}"  # centered vertically
        )

        # Check for background music
        music_path = self._pick_music()

        if music_path:
            log.info(f"  Adding background music: {music_path.name}")
            # Mix voiceover + music, then add captions
            vol = self.cfg.background_music_volume
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video),
                "-i", str(audio),
                "-stream_loop", "-1", "-i", str(music_path),
                "-filter_complex",
                    f"[1:a]volume=1.0[vo];"
                    f"[2:a]volume={vol},atrim=0:{self._get_duration(audio)},asetpts=PTS-STARTPTS[bg];"
                    f"[vo][bg]amix=inputs=2:duration=first[aout]",
                "-map", "0:v",
                "-map", "[aout]",
                "-vf", f"subtitles={captions}:force_style='{subtitle_style}'",
                "-t", str(self._get_duration(audio)),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                "-c:a", "aac", "-b:a", "192k",
                str(output)
            ]
        else:
            cmd = [
                "ffmpeg", "-y",
                "-i", str(video),
                "-i", str(audio),
                "-map", "0:v",
                "-map", "1:a",
                "-vf", f"subtitles={captions}:force_style='{subtitle_style}'",
                "-t", str(self._get_duration(audio)),
                "-c:v", "libx264", "-preset", "fast", "-crf", "20",
                "-c:a", "aac", "-b:a", "192k",
                str(output)
            ]

        log.info("  Rendering final video...")
        self._run(cmd)

    def _pick_music(self) -> Path | None:
        music_dir = Path(self.cfg.background_music_dir)
        if not music_dir.exists():
            return None
        tracks = list(music_dir.glob("*.mp3")) + list(music_dir.glob("*.wav"))
        return random.choice(tracks) if tracks else None

    def _run(self, cmd: list):
        result = subprocess.run(cmd, capture_output=True, text=True)
        if result.returncode != 0:
            raise RuntimeError(f"FFmpeg error:\n{result.stderr[-2000:]}")
