#!/usr/bin/env python3
"""
app.py — Interactive interface for the Viral AI Video Pipeline
Run with: python3 app.py
"""

import sys
import logging
from pathlib import Path
from datetime import datetime

from config import Config
from steps.script_generator import ScriptGenerator
from steps.voiceover import VoiceoverGenerator
from steps.footage import FootageCollector
from steps.captions import CaptionGenerator
from steps.video_assembler import VideoAssembler
from steps.uploader import VideoUploader

# ── Logging — file only, keeps the UI clean ───────────────────────────────────
Path("logs").mkdir(exist_ok=True)
Path("output").mkdir(exist_ok=True)
Path("assets/music").mkdir(parents=True, exist_ok=True)

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(message)s",
    handlers=[logging.FileHandler("logs/pipeline.log")],
)
log = logging.getLogger(__name__)

# ── Colors ────────────────────────────────────────────────────────────────────
CYAN   = "\033[96m"
GREEN  = "\033[92m"
YELLOW = "\033[93m"
RED    = "\033[91m"
BOLD   = "\033[1m"
RESET  = "\033[0m"

def banner():
    print(f"""
{CYAN}{BOLD}╔══════════════════════════════════════════╗
║       VIRAL AI VIDEO PIPELINE            ║
╚══════════════════════════════════════════╝{RESET}
""")

def step(n, total, msg):
    print(f"\n{CYAN}[{n}/{total}]{RESET} {msg}...", flush=True)

def success(msg):
    print(f"{GREEN}✓ {msg}{RESET}", flush=True)

def warn(msg):
    print(f"{YELLOW}⚠ {msg}{RESET}", flush=True)

def error(msg):
    print(f"{RED}✗ {msg}{RESET}", flush=True)

def ask(prompt, default=None):
    suffix = f" [{default}]" if default else ""
    try:
        val = input(f"{YELLOW}{prompt}{suffix}: {RESET}").strip()
        return val if val else default
    except (KeyboardInterrupt, EOFError):
        print("\n\nGoodbye!")
        sys.exit(0)

# ── Pre-flight checks ─────────────────────────────────────────────────────────

def preflight_check():
    """Check everything is configured before we start. Guide user to fix anything missing."""
    cfg = Config()
    all_good = True

    print(f"{BOLD}Checking configuration...{RESET}")

    # Pexels key
    if not cfg.pexels_api_key:
        error("PEXELS_API_KEY not set in .env")
        print(f"  → Get a free key at {CYAN}pexels.com/api{RESET} then add it to your .env file")
        print(f"  → Run: {CYAN}vim .env{RESET}  and paste your key after PEXELS_API_KEY=")
        all_good = False
    else:
        success("Pexels API key found")

    # YouTube credentials
    if not Path(cfg.youtube_client_secrets).exists():
        warn("client_secrets.json not found — videos will be saved locally but NOT uploaded to YouTube")
        print(f"  → See README.md for YouTube setup instructions (takes ~5 minutes)")
        print(f"  → You can still make videos, they just won't auto-upload\n")
    else:
        success("YouTube credentials found")

    # Ollama server
    try:
        import requests
        r = requests.get("http://localhost:11434/api/tags", timeout=3)
        r.raise_for_status()
        models = [m["name"] for m in r.json().get("models", [])]
        if any(m.startswith("phi3") for m in models):
            success("Ollama running with phi3 model")
        else:
            error(f"phi3 model not found. Run: ollama pull phi3")
            all_good = False
    except Exception:
        error("Ollama server not running")
        print(f"  → Run this in a separate terminal: {CYAN}ollama serve{RESET}")
        all_good = False

    if not all_good:
        print(f"\n{RED}Fix the errors above then run the app again.{RESET}\n")
        sys.exit(1)

    print()
    return cfg

# ── Length presets ─────────────────────────────────────────────────────────────

LENGTH_PRESETS = {
    "1": ("YouTube Short / TikTok / Reels",  55,  "short"),
    "2": ("3 minute video",                  180, "regular"),
    "3": ("5 minute video",                  300, "regular"),
    "4": ("10 minute video (mid-roll ads)",  600, "regular"),
    "5": ("15 minute video",                 900, "regular"),
    "6": ("Custom length",                     0, "regular"),
}

STYLE_OPTIONS = {
    "1": ("Facts",            "facts"),
    "2": ("Reddit Storytime", "reddit_storytime"),
    "3": ("Horror / Creepy",  "horror"),
    "4": ("Motivation",       "motivation"),
}

# ── Prompts ───────────────────────────────────────────────────────────────────

def prompt_user(cfg):
    banner()
    print("Answer a few questions and your video will be created automatically.\n")

    # Topic
    topic = ask("What is your video about? (e.g. '5 dark facts about the Roman Empire')")
    while not topic:
        error("Topic cannot be empty.")
        topic = ask("What is your video about?")

    # Style
    print(f"\n{YELLOW}What style of video?{RESET}")
    for key, (label, _) in STYLE_OPTIONS.items():
        print(f"  {CYAN}{key}{RESET}) {label}")
    style_choice = ask("Enter number", default="1")
    if style_choice not in STYLE_OPTIONS:
        style_choice = "1"
    style_label, style_key = STYLE_OPTIONS[style_choice]

    # Length
    print(f"\n{YELLOW}How long should the video be?{RESET}")
    for key, (label, seconds, _) in LENGTH_PRESETS.items():
        if key == "6":
            print(f"  {CYAN}{key}{RESET}) {label}")
        else:
            dur = f"{seconds}s" if seconds < 60 else f"{seconds//60} min"
            print(f"  {CYAN}{key}{RESET}) {label}  ({dur})")

    length_choice = ask("Enter number", default="1")
    if length_choice not in LENGTH_PRESETS:
        length_choice = "1"

    label, seconds, upload_type = LENGTH_PRESETS[length_choice]

    if length_choice == "6":
        while True:
            raw = ask("Enter video length in seconds (e.g. 120 for 2 minutes)")
            try:
                seconds = int(raw)
                upload_type = "short" if seconds <= 60 else "regular"
                break
            except (ValueError, TypeError):
                error("Please enter a number.")

    # Upload
    has_youtube = Path(cfg.youtube_client_secrets).exists()
    if has_youtube:
        upload_answer = ask("Upload to YouTube when done? (y/n)", default="y")
        skip_upload = upload_answer.lower() != "y"
    else:
        warn("YouTube not configured — video will be saved locally only")
        skip_upload = True

    # Summary
    upload_type_label = "YouTube Short" if upload_type == "short" else "Regular YouTube video"
    print(f"""
{BOLD}── Your video ───────────────────────────{RESET}
  Topic  : {topic}
  Style  : {style_label}
  Length : {seconds}s — {upload_type_label}
  Upload : {'Yes → YouTube' if not skip_upload else 'No — save locally only'}
{BOLD}─────────────────────────────────────────{RESET}""")

    confirm = ask("Start? (y/n)", default="y")
    if confirm.lower() != "y":
        print("Cancelled.")
        sys.exit(0)

    return topic, style_key, seconds, upload_type, skip_upload

# ── Pipeline ──────────────────────────────────────────────────────────────────

def run_pipeline(topic, style, length_seconds, upload_type, skip_upload, cfg):
    cfg.video_style = style
    cfg.video_length_seconds = length_seconds
    cfg.output_resolution = (1080, 1920) if upload_type == "short" else (1920, 1080)

    run_id = datetime.now().strftime("%Y%m%d_%H%M%S")
    run_dir = Path("output") / run_id
    run_dir.mkdir(parents=True, exist_ok=True)

    log.info(f"=== Pipeline run {run_id} | topic={topic!r} | style={style} | length={length_seconds}s ===")

    total = 6

    try:
        step(1, total, "Generating script with AI")
        script_gen = ScriptGenerator(cfg)
        script = script_gen.generate(topic=topic)
        (run_dir / "script.txt").write_text(script.full_text)
        success(f"Script ready — {script.word_count} words")
        print(f"   Title: {BOLD}{script.title}{RESET}")

        step(2, total, "Generating voiceover")
        vo_gen = VoiceoverGenerator(cfg)
        audio_path = vo_gen.generate(script.narration, run_dir / "voiceover.mp3")
        success("Voiceover ready")

        step(3, total, "Downloading footage")
        footage = FootageCollector(cfg)
        clips = footage.collect(script.search_queries, run_dir / "clips")
        success(f"Downloaded {len(clips)} clips")

        step(4, total, "Generating captions")
        caption_gen = CaptionGenerator(cfg)
        srt_path = caption_gen.transcribe(audio_path, run_dir / "captions.srt")
        success("Captions ready")

        step(5, total, "Assembling video")
        assembler = VideoAssembler(cfg)
        video_path = assembler.assemble(
            clips=clips,
            audio=audio_path,
            captions=srt_path,
            output=run_dir / "final.mp4",
        )
        size_mb = video_path.stat().st_size // (1024 * 1024)
        success(f"Video assembled ({size_mb}MB)")

        if skip_upload:
            step(6, total, "Skipping upload")
            success(f"Video saved to: {video_path}")
        else:
            step(6, total, f"Uploading to YouTube as {'Short' if upload_type == 'short' else 'regular video'}")
            uploader = VideoUploader(cfg)
            url = uploader.upload(
                video_path=video_path,
                title=script.title,
                description=script.description,
                tags=script.tags,
            )
            success(f"Uploaded → {url}")

        print(f"""
{GREEN}{BOLD}╔══════════════════════════════════════════╗
║           ALL DONE! 🎉                   ║
╚══════════════════════════════════════════╝{RESET}
  Output : {run_dir}
""")
        return True

    except Exception as e:
        error(f"Pipeline failed: {e}")
        log.error(f"Pipeline failed: {e}", exc_info=True)
        print(f"  Check {CYAN}logs/pipeline.log{RESET} for details.")
        return False

# ── Entry point ───────────────────────────────────────────────────────────────

def main():
    cfg = preflight_check()

    while True:
        topic, style, length_seconds, upload_type, skip_upload = prompt_user(cfg)
        print()
        run_pipeline(topic, style, length_seconds, upload_type, skip_upload, cfg)

        another = ask("\nMake another video? (y/n)", default="n")
        if another.lower() != "y":
            print("\nGoodbye!\n")
            break

if __name__ == "__main__":
    main()
