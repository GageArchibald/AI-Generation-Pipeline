#!/usr/bin/env python3
"""
Viral AI Video Pipeline
-----------------------
Full automation: topic → script → voiceover → visuals → captions → video → upload

Usage:
    python pipeline.py                        # Run once with topic from topics.txt
    python pipeline.py --topic "5 dark facts" # Run with specific topic
    python pipeline.py --schedule             # Run on repeat (daily)
    python pipeline.py --skip-upload          # Build video but don't upload
"""

import argparse
import logging
import sys
from pathlib import Path
from datetime import datetime

from config import Config
from steps.script_generator import ScriptGenerator
from steps.voiceover import VoiceoverGenerator
from steps.footage import FootageCollector
from steps.captions import CaptionGenerator
from steps.video_assembler import VideoAssembler
from steps.uploader import VideoUploader
from steps.scheduler import Scheduler

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler("logs/pipeline.log"),
    ],
)
log = logging.getLogger(__name__)


def run_pipeline(topic: str | None = None, skip_upload: bool = False) -> Path | None:
    cfg = Config()
    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path("output") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    log.info(f"=== Starting pipeline run {run_id} ===")

    try:
        # 1. Generate script
        log.info("Step 1/6: Generating script...")
        script_gen = ScriptGenerator(cfg)
        script = script_gen.generate(topic=topic)
        (run_dir / "script.txt").write_text(script.full_text)
        log.info(f"Script: {script.title!r} ({script.word_count} words)")

        # 2. Generate voiceover
        log.info("Step 2/6: Generating voiceover...")
        vo_gen = VoiceoverGenerator(cfg)
        audio_path = vo_gen.generate(script.narration, run_dir / "voiceover.mp3")
        log.info(f"Audio saved: {audio_path}")

        # 3. Collect footage
        log.info("Step 3/6: Collecting footage...")
        footage = FootageCollector(cfg)
        clips = footage.collect(script.search_queries, run_dir / "clips")
        log.info(f"Collected {len(clips)} clips")

        # 4. Generate captions
        log.info("Step 4/6: Generating captions...")
        caption_gen = CaptionGenerator(cfg)
        srt_path = caption_gen.transcribe(audio_path, run_dir / "captions.srt")
        log.info(f"Captions saved: {srt_path}")

        # 5. Assemble video
        log.info("Step 5/6: Assembling video...")
        assembler = VideoAssembler(cfg)
        video_path = assembler.assemble(
            clips=clips,
            audio=audio_path,
            captions=srt_path,
            output=run_dir / "final.mp4",
        )
        log.info(f"Video saved: {video_path}")

        # 6. Upload
        if skip_upload:
            log.info("Step 6/6: Skipping upload (--skip-upload flag set)")
        else:
            log.info("Step 6/6: Uploading video...")
            uploader = VideoUploader(cfg)
            url = uploader.upload(
                video_path=video_path,
                title=script.title,
                description=script.description,
                tags=script.tags,
            )
            log.info(f"Uploaded! URL: {url}")

        log.info(f"=== Pipeline complete! Output: {run_dir} ===")
        return video_path

    except Exception as e:
        log.error(f"Pipeline failed: {e}", exc_info=True)
        return None


def main():
    parser = argparse.ArgumentParser(description="Viral AI Video Pipeline")
    parser.add_argument("--topic", type=str, help="Video topic (overrides topics.txt)")
    parser.add_argument("--skip-upload", action="store_true", help="Build video but don't upload")
    parser.add_argument("--schedule", action="store_true", help="Run on a daily schedule")
    args = parser.parse_args()

    if args.schedule:
        scheduler = Scheduler()
        scheduler.start(lambda: run_pipeline(skip_upload=args.skip_upload))
    else:
        result = run_pipeline(topic=args.topic, skip_upload=args.skip_upload)
        sys.exit(0 if result else 1)


if __name__ == "__main__":
    main()
