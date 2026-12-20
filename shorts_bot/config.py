"""Ustawienia bota wczytywane z pliku .env (lub zmiennych środowiskowych)."""

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env")

# Styl obrazów dopisywany do każdego promptu sceny (styl animacji z gier typu Roblox).
DEFAULT_IMAGE_STYLE = (
    "3D render in the style of a Roblox animation, blocky low-poly characters with simple "
    "cartoon faces, small suburban town at night, dark blue moonlight with red and orange "
    "accent lights, cinematic camera angle, eerie mysterious mood, vertical composition, "
    "no text, no letters, no logos, no watermark"
)


@dataclass
class Config:
    claude_model: str
    image_provider: str
    voice_provider: str
    voice: str
    voice_rate: str
    subtitle_font: str
    subtitle_mode: str
    image_style: str
    music_volume: float
    replicate_token: str
    output_dir: Path
    data_dir: Path
    music_dir: Path
    fonts_dir: Path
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
        subtitle_font=os.getenv("SUBTITLE_FONT", "Bangers"),
        subtitle_mode=os.getenv("SUBTITLE_MODE", "word"),
        image_style=os.getenv("IMAGE_STYLE", DEFAULT_IMAGE_STYLE),
        music_volume=float(os.getenv("MUSIC_VOLUME", "0.12")),
        replicate_token=os.getenv("REPLICATE_API_TOKEN", ""),
        output_dir=ROOT / "output",
        data_dir=ROOT / "data",
        music_dir=ROOT / "assets" / "music",
        fonts_dir=ROOT / "assets" / "fonts",
    )
    if demo:
        # Tryb demo działa bez kluczy i bez internetu.
        cfg.image_provider = "placeholder"
        cfg.voice_provider = "silent"
    return cfg
