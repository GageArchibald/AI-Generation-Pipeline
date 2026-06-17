# Viral AI Video Pipeline

Fully automated pipeline: **topic → script → voiceover → footage → captions → video → upload**

100% free. No API keys for AI. Everything runs locally or uses free tiers.

---

## What it does

1. **Picks a topic** from `topics.txt` (or you pass one via CLI)
2. **Generates a script** using Ollama + Llama 3.2 (runs on your machine, free)
3. **Creates a voiceover** using Edge TTS (Microsoft's neural voices, no key needed)
4. **Downloads footage** from Pexels API (free, 200 req/hour)
5. **Transcribes captions** using OpenAI Whisper (runs locally, free)
6. **Assembles the video** with FFmpeg (clips + audio + captions + music)
7. **Uploads to YouTube** via the official YouTube Data API (free quota)

Output: a vertical 1080×1920 MP4 ready for YouTube Shorts, TikTok, and Instagram Reels.

---

## Setup

### 1. Install Ollama (free local AI)

```bash
# macOS / Linux
curl -fsSL https://ollama.com/install.sh | sh

# Windows: download installer at https://ollama.com/download
```

Then pull a model (pick one):
```bash
ollama pull llama3.2    # recommended — fast, 2GB
ollama pull mistral     # great at JSON output
ollama pull gemma2      # Google's model, very capable
```

Ollama runs as a background service automatically after install.

### 2. Install FFmpeg

```bash
brew install ffmpeg          # macOS
sudo apt install ffmpeg      # Ubuntu/Debian
choco install ffmpeg         # Windows
```

### 3. Install Python dependencies

```bash
pip install -r requirements.txt
```

### 4. Get your one free API key

```bash
cp .env.example .env
```

Edit `.env` — you only need one key:

| Key | Where | Cost |
|-----|-------|------|
| `PEXELS_API_KEY` | [pexels.com/api](https://www.pexels.com/api/) | 100% free |

### 5. Set up YouTube upload (one-time, optional)

1. Go to [console.cloud.google.com](https://console.cloud.google.com)
2. Create a project → Search "YouTube Data API v3" → Enable it
3. Go to **Credentials** → **Create Credentials** → **OAuth 2.0 Client ID**
4. Choose **Desktop app**, download the JSON
5. Rename it to `client_secrets.json` and place it in the project folder
6. First run opens a browser for Google auth — token cached after that

### 6. (Optional) Add background music

Drop royalty-free `.mp3` files into `assets/music/`.
Free sources: [YouTube Audio Library](https://studio.youtube.com/channel/UC/music), [Pixabay Music](https://pixabay.com/music/), [Free Music Archive](https://freemusicarchive.org)

---

## Usage

```bash
# Run once (picks random topic from topics.txt)
python pipeline.py

# Run with a specific topic
python pipeline.py --topic "5 dark facts about the human brain"

# Build video but don't upload yet
python pipeline.py --skip-upload

# Run on a daily schedule (posts every day at 9am)
python pipeline.py --schedule
```

---

## Configuration

Edit `config.py` to customize:

| Setting | Default | Options |
|---------|---------|---------|
| `ollama_model` | `llama3.2` | `mistral`, `gemma2`, `phi3` |
| `video_style` | `reddit_storytime` | `facts`, `horror`, `motivation` |
| `video_length_seconds` | `55` | Keep ≤60 for Shorts/TikTok |
| `tts_voice` | `en-US-GuyNeural` | Run `edge-tts --list-voices` |
| `whisper_model` | `base` | `tiny` (fastest) → `medium` (best) |
| `caption_font_size` | `72` | Bigger = more viral |
| `youtube_privacy` | `public` | `unlisted`, `private` |
| `schedule_time` | `09:00` | 24h format, local timezone |

---

## Project structure

```
viral_video_pipeline/
├── pipeline.py               # Main orchestrator
├── config.py                 # All settings
├── topics.txt                # Topic pool (edit this!)
├── requirements.txt
├── .env                      # Your Pexels key (never commit)
├── assets/
│   └── music/                # Drop .mp3 files here
├── steps/
│   ├── script_generator.py   # Ollama → script
│   ├── voiceover.py          # Edge TTS voiceover
│   ├── footage.py            # Pexels API clips
│   ├── captions.py           # Whisper → SRT captions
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
| Script generation | Ollama (local) | $0 |
| Voiceover | Edge TTS | $0 |
| Stock footage | Pexels API | $0 |
| Captions | Whisper (local) | $0 |
| Video editing | FFmpeg (local) | $0 |
| YouTube upload | YouTube Data API | $0 |
| **Total** | | **$0/month** |

---

## Troubleshooting

**`Ollama is not running`** — Open a terminal and run `ollama serve`, or reinstall Ollama (it auto-starts on most systems)

**Script is garbled JSON** — Switch to `mistral` model in config.py — it's more reliable with JSON output

**`FFmpeg not found`** — Install FFmpeg and make sure it's on your PATH

**`No Pexels results`** — Query too specific; the pipeline falls back to other clips automatically

**`Whisper model not found`** — First run downloads the model (~75MB for `base`); needs internet once

**`YouTube auth failed`** — Delete `youtube_token.pickle` and re-authenticate
