#!/bin/bash
# setup.sh — One-shot setup for the Viral AI Video Pipeline
# Run with: bash setup.sh

echo ""
echo "╔══════════════════════════════════════════╗"
echo "║    VIRAL AI VIDEO PIPELINE — SETUP       ║"
echo "╚══════════════════════════════════════════╝"
echo ""

# ── 1. FFmpeg ──────────────────────────────────────────────────────────────────
echo "[1/6] Checking FFmpeg..."
if command -v ffmpeg &> /dev/null; then
    echo "✓ FFmpeg already installed"
else
    echo "  Installing FFmpeg..."
    sudo apt install -y ffmpeg
    echo "✓ FFmpeg installed"
fi

# ── 2. Ollama ─────────────────────────────────────────────────────────────────
echo ""
echo "[2/6] Checking Ollama..."
if command -v ollama &> /dev/null; then
    echo "✓ Ollama already installed"
else
    echo "  Installing Ollama..."
    curl -fsSL https://ollama.com/install.sh | sh
    if [ $? -ne 0 ]; then
        echo "  ⚠ Ollama install failed — try again with: curl -fsSL https://ollama.com/install.sh | sh"
        echo "  Then re-run this script."
        exit 1
    fi
    echo "✓ Ollama installed"
fi

# ── 3. Start Ollama server ────────────────────────────────────────────────────
echo ""
echo "[3/6] Checking Ollama server..."
if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
    echo "✓ Ollama server already running"
else
    echo "  Starting Ollama server in the background..."
    ollama serve > /dev/null 2>&1 &
    sleep 4
    if curl -s http://localhost:11434/api/tags > /dev/null 2>&1; then
        echo "✓ Ollama server started"
    else
        echo "  ⚠ Ollama server did not start. Run 'ollama serve' in a separate terminal then re-run this script."
        exit 1
    fi
fi

# ── 4. Pull AI model ──────────────────────────────────────────────────────────
echo ""
echo "[4/6] Checking AI model (phi3)..."
if ollama list | grep -q "phi3"; then
    echo "✓ phi3 already downloaded"
else
    echo "  Downloading phi3 (~2.3GB — grab a coffee, this takes a few minutes)..."
    ollama pull phi3
    echo "✓ phi3 model ready"
fi

# ── 5. Python packages ────────────────────────────────────────────────────────
echo ""
echo "[5/6] Installing Python packages..."
pip install -r requirements.txt --break-system-packages -q
echo "✓ Python packages installed"

# ── 6. Project directories ────────────────────────────────────────────────────
echo ""
echo "[6/6] Creating project folders..."
mkdir -p logs output assets/music
echo "✓ Folders ready"

# ── API key setup ─────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║         ALMOST DONE — 2 MORE STEPS       ║"
echo "╚══════════════════════════════════════════╝"

# .env / Pexels
if [ ! -f .env ]; then
    cp .env.example .env
    echo ""
    echo "STEP A — Pexels API key (free stock footage)"
    echo "─────────────────────────────────────────────"
    echo "  1. Open this URL in your browser: https://www.pexels.com/api/"
    echo "  2. Click 'Get Started' and create a free account"
    echo "  3. Copy your API key from the page"
    echo ""
    read -p "  Paste your Pexels API key here: " PEXELS_KEY
    if [ -n "$PEXELS_KEY" ]; then
        sed -i "s/PEXELS_API_KEY=.*/PEXELS_API_KEY=$PEXELS_KEY/" .env
        echo "✓ Pexels key saved"
    else
        echo "  ⚠ No key entered. Edit .env manually before running the app."
    fi
else
    echo "✓ .env already configured"
fi

# YouTube setup
echo ""
echo "STEP B — YouTube upload (optional but recommended)"
echo "─────────────────────────────────────────────────────"
if [ -f client_secrets.json ]; then
    echo "✓ client_secrets.json already present — YouTube upload ready"
else
    echo "  To enable automatic YouTube uploads, follow these steps:"
    echo ""
    echo "  1. Go to https://console.cloud.google.com"
    echo "  2. Create a new project (name it anything)"
    echo "  3. Search for 'YouTube Data API v3' and Enable it"
    echo "  4. Go to APIs & Services → Credentials"
    echo "  5. Click Create Credentials → OAuth 2.0 Client ID"
    echo "  6. If prompted, configure consent screen:"
    echo "     - Choose External, fill in app name + your email"
    echo "     - Click Save and Continue through all steps"
    echo "  7. Back on Create Credentials → choose Desktop app → Create"
    echo "  8. Download the JSON file"
    echo "  9. Rename it to client_secrets.json"
    echo " 10. Move it into this folder: $(pwd)"
    echo " 11. Go to APIs & Services → OAuth consent screen → Test users"
    echo " 12. Add your Google email address as a test user"
    echo ""
    echo "  ℹ You can skip this for now and the app will still work —"
    echo "    videos will be saved locally but not uploaded."
    echo ""
    read -p "  Have you added client_secrets.json? (y/n): " YT_DONE
    if [ "$YT_DONE" = "y" ]; then
        if [ -f client_secrets.json ]; then
            echo "✓ client_secrets.json found — YouTube upload enabled"
        else
            echo "  ⚠ client_secrets.json not found in $(pwd) — check the filename and location"
        fi
    else
        echo "  → Skipping YouTube setup. Run 'bash setup.sh' again after adding client_secrets.json"
    fi
fi

# ── Done ──────────────────────────────────────────────────────────────────────
echo ""
echo "╔══════════════════════════════════════════╗"
echo "║           SETUP COMPLETE! 🎉             ║"
echo "╚══════════════════════════════════════════╝"
echo ""
echo "  Start the app with:"
echo ""
echo "    python3 app.py"
echo ""
