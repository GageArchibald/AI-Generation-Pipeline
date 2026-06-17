# Viral AI Video Pipeline

Fully automated pipeline: **topic → script → voiceover → footage → captions → video → upload**

100% free. No paid AI APIs. Everything runs locally or uses free tiers.

---

## Quick Start

**If you downloaded the zip:**
```bash
unzip viral_video_pipeline.zip
cd viral_video_pipeline
```

**If you cloned from GitHub:**
```bash
git clone https://github.com/yourusername/viral-video-pipeline.git
cd viral-video-pipeline
```

**Then for either:**
```bash
bash setup.sh
python3 app.py
```

That's it. The setup script handles FFmpeg, Ollama, the AI model, and Python packages automatically. It also skips anything already installed so it's safe to run multiple times.

---

## Files you must create yourself (not included in this repo)

This project never commits secrets to git — that means three files will not exist after cloning or unzipping. You must create them yourself before running the app. `setup.sh` walks you through two of them automatically, but here's the full picture:

| File | What it's for | How to create it |
|------|---------------|-------------------|
| `.env` | Your Pexels API key | `cp .env.example .env` then edit it (setup.sh does this for you) |
| `client_secrets.json` | YouTube OAuth credentials | Download from Google Cloud Console — see YouTube setup below |
| `youtube_token.pickle` | Saved YouTube login | Created automatically the first time you upload a video — do not create manually |

If you skip `.env` or `client_secrets.json`, the app will tell you exactly what's missing and how to fix it when you run it — it won't fail silently.

---

## What it does

1. **You type a topic** — e.g. "5 dark facts about the Roman Empire"
2. **Pick a style** — Facts, Reddit Storytime, Horror, or Motivation
3. **Pick a length** — Short (under 60s) or long-form (3, 5, 10, 15 min)
4. **Everything else is automatic:**
   - AI writes the script (Ollama + phi3, runs on your machine)
   - Voiceover generated (Microsoft Edge TTS, no key needed)
   - Stock footage downloaded (Pexels API, free)
   - Captions transcribed (OpenAI Whisper, runs locally)
   - Video assembled (FFmpeg, runs locally)
   - Uploaded to YouTube automatically

**Short videos (under 60s)** are uploaded as YouTube Shorts (vertical 1080x1920)
**Long videos (over 60s)** are uploaded as regular YouTube videos (horizontal 1920x1080)

---

## Setup in detail

### What setup.sh does

The setup script checks each dependency and only installs what's missing:

| Step | What it does | Skips if... |
|------|-------------|-------------|
| FFmpeg | `sudo apt install ffmpeg` | Already installed |
| Ollama | Downloads and installs Ollama | Already installed |
| Ollama server | Starts the background server | Already running |
| phi3 model | Downloads 2.3GB AI model | Already downloaded |
| Python packages | `pip install -r requirements.txt` | Always runs |
| Directories | Creates logs/, output/, assets/music/ | Already exist |
| .env | Copies .env.example to .env | Already exists |

### Getting your free Pexels API key

`setup.sh` prompts you for this automatically, but if you need to do it manually:
1. Go to **pexels.com/api**
2. Click Get Started, create a free account
3. Copy your API key
4. Open `.env` and paste it after `PEXELS_API_KEY=`

### YouTube upload setup (one-time)

`setup.sh` walks you through this interactively, but here it is in full:

1. Go to **console.cloud.google.com**
2. Create a project → search **YouTube Data API v3** → Enable it
3. Go to **APIs & Services** → **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
4. You may need to configure the OAuth consent screen first:
   - Choose **External**
   - Fill in app name and your email
   - Click Save and Continue through the rest
5. Back on Create Credentials → choose **Desktop app** → Create
6. Download the JSON file, rename it to `client_secrets.json`
7. Place `client_secrets.json` in the project folder (same level as `pipeline.py`)
8. Go to **APIs & Services** → **OAuth consent screen** → **Test users** → add your Google email
9. First time you upload, a browser window opens for Google auth — approve it, and `youtube_token.pickle` is created automatically. No more prompts after that.

**YouTube upload is free** — 10,000 quota units per day, each upload costs 1,600 units = 6 uploads per day free.

**You can skip YouTube setup entirely** — the app still works and saves finished videos locally in `output/`, you just won't get automatic uploading until you add `client_secrets.json` later.

---

## Running the app

```bash
python3 app.py
```

You'll be prompted for:
- **Topic** — what the video is about
- **Style** — Facts / Reddit Storytime / Horror / Motivation
- **Length** — choose from presets or enter a custom number of seconds
- **Upload** — yes or no

After the video is made, you'll be asked if you want to make another one.

---

## Video length guide

| Preset | Length | Best for | Notes |
|--------|--------|----------|-------|
| 1 | 55s | YouTube Shorts, TikTok, Reels | **Best for growth**, vertical format |
| 2 | 3 min | YouTube | Good watch time |
| 3 | 5 min | YouTube | Good watch time |
| 4 | 10 min | YouTube | Unlocks mid-roll ads |
| 5 | 15 min | YouTube | Most ad revenue |
| 6 | Custom | Anything | Enter your own seconds |

**Tips for longer videos:**
- Switch to `mistral` for better long-form scripts — phi3 can lose coherence past 5 minutes
- Run `ollama pull mistral` then set `ollama_model: str = "mistral"` in config.py
- Longer videos loop footage automatically — drop your own clips in `assets/clips/` for more variety

---

## Configuration

All settings are in `config.py`:

| Setting | Default | Description |
|---------|---------|-------------|
| `ollama_model` | `phi3` | AI model for scripts. Options: `mistral`, `gemma2`, `llama3.2` |
| `video_style` | `reddit_storytime` | Default style if not using app.py |
| `video_length_seconds` | `55` | Default length if not using app.py |
| `tts_engine` | `edge` | Voiceover engine: `edge`, `kokoro`, `gtts` |
| `tts_voice` | `en-US-GuyNeural` | Run `edge-tts --list-voices` for all options |
| `whisper_model` | `base` | Caption accuracy: `tiny` (fast) → `medium` (accurate) |
| `caption_font_size` | `72` | Bigger = more viral |
| `youtube_privacy` | `public` | `public`, `unlisted`, or `private` |
| `schedule_time` | `09:00` | Time for daily auto-run (24h, local timezone) |

---

## Command line usage

The original command line interface still works alongside the app:

```bash
python3 pipeline.py --topic "5 dark facts"   # specific topic
python3 pipeline.py --skip-upload            # build video, don't upload
python3 pipeline.py --schedule               # run daily at scheduled time
```

---

## Project structure

```
viral_video_pipeline/
├── app.py               # Interactive interface — start here
├── pipeline.py          # Command line interface
├── config.py            # All settings
├── setup.sh             # One-command setup script
├── topics.txt           # Topic pool for automated runs
├── requirements.txt     # Python dependencies
├── .env                 # Your Pexels API key (never commit this)
├── client_secrets.json  # YouTube OAuth credentials (never commit this)
├── assets/
│   └── music/           # Drop royalty-free .mp3 files here
├── steps/
│   ├── script_generator.py   # Ollama → script
│   ├── voiceover.py          # Edge TTS voiceover
│   ├── footage.py            # Pexels API footage
│   ├── captions.py           # Whisper captions
│   ├── video_assembler.py    # FFmpeg assembly
│   ├── uploader.py           # YouTube upload
│   └── scheduler.py          # Daily scheduler
└── output/
    └── YYYYMMDD_HHMMSS/      # One folder per run
        ├── script.txt
        ├── voiceover.mp3
        ├── captions.srt
        ├── clips/
        └── final.mp4
```

---

## Cost breakdown

| Component | Tool | Cost |
|-----------|------|------|
| Script generation | Ollama + phi3 (local) | $0 |
| Voiceover | Microsoft Edge TTS | $0 |
| Stock footage | Pexels API | $0 |
| Captions | Whisper (local) | $0 |
| Video editing | FFmpeg (local) | $0 |
| YouTube upload | YouTube Data API | $0 |
| **Total** | | **$0/month** |

---

## Hardware requirements

| Component | Minimum | Recommended |
|-----------|---------|-------------|
| RAM | 8GB | 16GB+ |
| Storage | 10GB free | 20GB+ |
| CPU | Any modern x86 | 4+ cores |
| GPU | Not needed | Speeds up Whisper |
| OS | Ubuntu/Debian/PopOS | Any Linux or macOS |

Tested on a Lenovo T480 (i5-8350U, 32GB RAM) running Pop!_OS — total time per video ~8-12 minutes.

---

## Troubleshooting

**`Ollama is not running`**
Run `ollama serve` in a separate terminal, or reinstall Ollama — it should auto-start on most systems.

**`404 error on Ollama API`**
Your config.py has the wrong model name. Run `ollama list` to see what's installed, then update `ollama_model` in config.py to match.

**Script is garbled or missing fields**
Switch to `mistral` — it handles JSON output more reliably than phi3 on some hardware.

**`FFmpeg not found`**
Run `sudo apt install ffmpeg` and make sure it's on your PATH.

**`No Pexels results`**
Your search query is too specific. The pipeline falls back to other clips automatically.

**`Whisper downloading model`**
First run downloads the model (~75MB for `base`). Needs internet once, then works offline.

**`YouTube auth failed` or `Unauthorized`**
- Make sure you have a YouTube channel created at youtube.com
- Make sure your Google email is added as a test user in Google Cloud Console → APIs & Services → OAuth consent screen → Test users
- Delete `youtube_token.pickle` and re-authenticate

**`externally managed environment` pip error**
Run: `pip install -r requirements.txt --break-system-packages`

**Setup script fails on Ollama install**
Ollama's servers occasionally time out. Just run `bash setup.sh` again — it skips everything already installed.
