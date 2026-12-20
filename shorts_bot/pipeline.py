"""Cały proces: scenariusz → obrazy → lektor → napisy → wideo → pliki do publikacji."""

import json
import re
import unicodedata
from datetime import datetime
from pathlib import Path

from .config import Config
from .images import generate_images
from .script_writer import ShortScript, demo_script, write_script
from .subtitles import write_ass
from .video import audio_duration, render
from .voice import Word, synthesize


def _slug(text: str) -> str:
    text = unicodedata.normalize("NFKD", text.replace("ł", "l").replace("Ł", "L"))
    text = text.encode("ascii", "ignore").decode()
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:40] or "short"


def _history_path(cfg: Config) -> Path:
    return cfg.data_dir / "history.json"


def _load_history(cfg: Config) -> list[dict]:
    path = _history_path(cfg)
    return json.loads(path.read_text(encoding="utf-8")) if path.exists() else []


def _save_history(cfg: Config, history: list[dict]) -> None:
    cfg.data_dir.mkdir(parents=True, exist_ok=True)
    _history_path(cfg).write_text(json.dumps(history, ensure_ascii=False, indent=2), encoding="utf-8")


def scene_durations(script: ShortScript, words: list[Word], total: float) -> list[float]:
    """Dzieli nagranie lektora na sceny proporcjonalnie do liczby słów w każdej scenie."""
    counts = [len(re.findall(r"\w+", s.narration)) or 1 for s in script.scenes]
    all_words = sum(counts)
    starts, cumulative = [0.0], 0
    for count in counts[:-1]:
        cumulative += count
        idx = min(len(words) - 1, round(cumulative / all_words * len(words)))
        starts.append(words[idx].start)
    ends = starts[1:] + [total]
    return [max(0.5, e - s) for s, e in zip(starts, ends)]


def make_short(cfg: Config, demo: bool = False, topic: str | None = None, sample: bool = False) -> Path:
    history = _load_history(cfg)

    print("1/5 Piszę scenariusz…")
    script = demo_script() if demo or sample else write_script(
        cfg.claude_model, [h["city_rule"] for h in history], topic)
    print(f"    Tytuł: {script.title}")

    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    work = cfg.output_dir / f"{stamp}_{_slug(script.title)}"
    work.mkdir(parents=True, exist_ok=True)

    print(f"2/5 Generuję {len(script.scenes)} obrazów ({cfg.image_provider})…")
    images = generate_images([s.image_prompt for s in script.scenes], work, cfg.image_provider,
                             cfg.replicate_token, cfg.image_style, cfg.width, cfg.height)

    print(f"3/5 Nagrywam lektora ({cfg.voice_provider})…")
    voice_path = work / "voice.mp3"
    words = synthesize(script.narration, voice_path, cfg.voice_provider, cfg.voice, cfg.voice_rate)
    total = audio_duration(voice_path)

    print("4/5 Tworzę napisy…")
    subs_path = work / "subs.ass"
    write_ass(words, subs_path, cfg.subtitle_font, cfg.width, cfg.height, cfg.subtitle_mode)

    print("5/5 Montuję wideo…")
    video_path = work / "video.mp4"
    render(work, images, scene_durations(script, words, total), voice_path, subs_path,
           video_path, cfg.music_dir, cfg.fonts_dir, cfg.music_volume, cfg.width, cfg.height, cfg.fps)

    for tmp in list(work.glob("clip_*.mp4")) + [work / "slides.mp4", work / "clips.txt"]:
        tmp.unlink(missing_ok=True)

    hashtags = " ".join(f"#{h.lstrip('#')}" for h in script.hashtags)
    (work / "opis.txt").write_text(
        f"TYTUŁ:\n{script.title}\n\nOPIS:\n{script.description}\n\n{hashtags}\n\n"
        f"SCENARIUSZ:\n{script.narration}\n", encoding="utf-8")
    (work / "meta.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")

    if not demo:
        history.append({"date": stamp, "title": script.title, "city_rule": script.city_rule,
                        "folder": work.name, "status": "do_akceptacji"})
        _save_history(cfg, history)

    print(f"Gotowe ({total:.0f} s): {video_path}")
    return video_path
