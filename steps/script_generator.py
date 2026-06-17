"""
steps/script_generator.py
Uses Ollama (local, free) to generate viral short-form video scripts.
Install Ollama: https://ollama.com/download
Then run: ollama pull phi3
"""

import json
import random
import re
from dataclasses import dataclass
from pathlib import Path

import requests

OLLAMA_URL = "http://localhost:11434/api/generate"

STYLE_PROMPTS = {
    "reddit_storytime": """You write viral Reddit-style storytime scripts for short-form video.
Use a conversational, slightly dramatic tone. Hook the viewer in the first 5 words.
Structure: jaw-dropping hook → quick context → escalating story beats → satisfying punchline/twist.""",

    "facts": """You write viral 'dark/surprising facts' scripts for short-form video.
Each fact must be genuinely surprising. Start each with a punchy declarative hook.
Keep facts concise. End with the most shocking fact saved for last.""",

    "horror": """You write eerie, atmospheric horror/creepy facts scripts for short-form video.
Build dread slowly. Use short punchy sentences for impact. End on an unsettling note.""",

    "motivation": """You write motivational short-form video scripts with a punchy, no-BS tone.
Hook with a bold counterintuitive statement. Build momentum. End with a call to action.""",
}


@dataclass
class Script:
    title: str
    description: str
    tags: list[str]
    narration: str
    search_queries: list[str]
    full_text: str

    @property
    def word_count(self):
        return len(self.narration.split())


class ScriptGenerator:
    def __init__(self, cfg):
        self.cfg = cfg
        self._verify_ollama()

    def _verify_ollama(self):
        """Check Ollama is running AND the configured model is available."""
        # Check server
        try:
            r = requests.get("http://localhost:11434/api/tags", timeout=5)
            r.raise_for_status()
        except Exception:
            raise RuntimeError(
                "\n  Ollama server is not running.\n"
                "  Fix: open a new terminal and run: ollama serve\n"
                "  Then try again."
            )

        # Check model is downloaded
        models = [m["name"] for m in r.json().get("models", [])]
        model = self.cfg.ollama_model
        # Match e.g. "phi3" against "phi3:latest"
        if not any(m.startswith(model.split(":")[0]) for m in models):
            raise RuntimeError(
                f"\n  Model '{model}' is not downloaded.\n"
                f"  Fix: run: ollama pull {model}\n"
                f"  Available models: {models if models else 'none'}"
            )

    def _pick_topic(self, topic: str | None) -> str:
        if topic:
            return topic
        topics_path = Path(self.cfg.topics_file)
        if topics_path.exists():
            lines = [l.strip() for l in topics_path.read_text().splitlines() if l.strip() and not l.startswith("#")]
            if lines:
                return random.choice(lines)
        return "5 surprising psychological facts about human behavior"

    def generate(self, topic: str | None = None) -> Script:
        topic = self._pick_topic(topic)
        style_prompt = STYLE_PROMPTS.get(self.cfg.video_style, STYLE_PROMPTS["facts"])
        target_words = int(self.cfg.video_length_seconds * 2.5)

        prompt = f"""{style_prompt}

Topic: {topic}
Target length: ~{target_words} words of narration (for a {self.cfg.video_length_seconds}-second video)

Respond with ONLY valid JSON — no explanation, no markdown, no extra text:
{{
  "title": "YouTube/TikTok title (max 100 chars, include numbers or curiosity gap)",
  "description": "2-3 sentence description for video platforms",
  "tags": ["tag1", "tag2", "tag3", "tag4", "tag5"],
  "narration": "Full script text for text-to-speech. No stage directions, no markdown, just words to be spoken.",
  "search_queries": ["visual scene 1", "visual scene 2", "visual scene 3", "visual scene 4"]
}}

Rules:
- narration must open with a hook in the first 8 words
- search_queries must be concrete visual scenes (e.g. "dark empty office at night", "crowded city street")
- output ONLY the JSON object, nothing else"""

        response = requests.post(OLLAMA_URL, json={
            "model": self.cfg.ollama_model,
            "prompt": prompt,
            "stream": False,
            "format": "json",
            "options": {
                "temperature": 0.8,
                "num_predict": 1500,
            }
        }, timeout=120)
        response.raise_for_status()

        raw = response.json()["response"].strip()
        raw = re.sub(r"^```json\s*|```\s*$", "", raw, flags=re.MULTILINE).strip()

        data = json.loads(raw)
        return Script(
            title=data["title"],
            description=data["description"],
            tags=data.get("tags", []),
            narration=data["narration"],
            search_queries=data.get("search_queries", [topic]),
            full_text=json.dumps(data, indent=2),
        )
