"""Ustawienia bota wczytywane z pliku .env (lub zmiennych środowiskowych)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")


@dataclass
class Config:
    claude_model: str
    image_provider: str
    voice_provider: str
    voice: str
    voice_rate: str
    subtitle_font: str
    music_volume: float
    replicate_token: str
    output_dir: Path
    data_dir: Path
    music_dir: Path
    width: int = 1080
    height: int = 1920
    fps: int = 30


def load_config(demo: bool = False) -> Config:
    cfg = Config(
        claude_model=os.getenv("CLAUDE_MODEL", "claude-haiku-5-5"),
        image_provider=os.getenv("IMAGE_PROVIDER", "replicate"),
        voice_provider=os.getenv("VOICE_PROVIDER", "edge"),
        voice=os.getenv("VOICE", "pl-PL-MarekNeural"),
        voice_rate=os.getenv("VOICE_RATE", "+8%"),
        subtitle_font=os.getenv("SUBTITLE_FONT", "Arial"),
        music_volume=float(os.getenv("MUSIC_VOLUME", "0.12")),
        replicate_token=os.getenv("REPLICATE_API_TOKEN", ""),
        output_dir=ROOT / "output",
        data_dir=ROOT / "data",
        music_dir=ROOT / "assets" / "music",
    )
    if demo:
        # Tryb demo działa bez kluczy i bez internetu.
        cfg.image_provider = "placeholder"
        cfg.voice_provider = "silent"
    return cfg
