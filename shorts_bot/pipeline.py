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


CHATGPT_STYLE = (
    "klockowy styl 3D jak w grach komputerowych (postacie z prostych bloków, proste "
    "twarze), małe miasteczko nocą, ciemnoniebieskie światło księżyca z czerwonymi "
    "i pomarańczowymi akcentami, filmowe ujęcie, tajemniczy, lekko straszny klimat"
)
IMAGE_EXTS = (".png", ".jpg", ".jpeg", ".webp")


def _new_script(cfg: Config, demo: bool, sample: bool, topic: str | None) -> ShortScript:
    print("Piszę scenariusz…")
    history = _load_history(cfg)
    script = demo_script() if demo or sample else write_script(
        cfg.claude_model, [h["city_rule"] for h in history], topic)
    print(f"    Tytuł: {script.title}")
    return script


def _new_folder(cfg: Config, script: ShortScript) -> tuple[Path, str]:
    stamp = datetime.now().strftime("%Y-%m-%d_%H%M%S")
    work = cfg.output_dir / f"{stamp}_{_slug(script.title)}"
    work.mkdir(parents=True, exist_ok=True)
    (work / "meta.json").write_text(script.model_dump_json(indent=2), encoding="utf-8")
    return work, stamp


def _remember(cfg: Config, script: ShortScript, work: Path, stamp: str, status: str) -> None:
    history = _load_history(cfg)
    history.append({"date": stamp, "title": script.title, "city_rule": script.city_rule,
                    "folder": work.name, "status": status})
    _save_history(cfg, history)


def make_short(cfg: Config, demo: bool = False, topic: str | None = None, sample: bool = False) -> Path:
    script = _new_script(cfg, demo, sample, topic)
    work, stamp = _new_folder(cfg, script)

    print(f"Generuję {len(script.scenes)} obrazów ({cfg.image_provider})…")
    images = generate_images([s.image_prompt for s in script.scenes], work, cfg.image_provider,
                             cfg.replicate_token, cfg.image_style, cfg.width, cfg.height)
    video = _assemble(cfg, script, work, images)
    if not demo:
        _remember(cfg, script, work, stamp, "do_akceptacji")
    return video


def prepare_manual(cfg: Config, topic: str | None = None, sample: bool = False) -> Path:
    """Tryb ChatGPT, krok 1: scenariusz i plik z promptami do wklejenia w ChatGPT."""
    script = _new_script(cfg, False, sample, topic)
    work, stamp = _new_folder(cfg, script)

    n = len(script.scenes)
    lines = [
        "=== WKLEJ TO NAJPIERW (jedna wiadomość) ===",
        f"Tworzę serię {n} obrazów do jednej krótkiej historii. Każdy obraz: format pionowy "
        f"9:16, {CHATGPT_STYLE}. Ta sama postać i to samo miasteczko na wszystkich obrazach. "
        "Bez żadnego tekstu, napisów i logo. Będę podawać kadry po kolei, a Ty generuj "
        "jeden obraz na każdą wiadomość.",
        "",
        "=== POTEM WKLEJAJ KADRY PO KOLEI ===",
    ]
    for i, scene in enumerate(script.scenes, start=1):
        lines += ["", f"Kadr {i} z {n} (zapisz jako scene_{i:02d}.png):", scene.image_prompt]
    (work / "prompty_chatgpt.txt").write_text("\n".join(lines) + "\n", encoding="utf-8")
    _remember(cfg, script, work, stamp, "czeka_na_obrazy")

    print(f"\nGotowe. Folder filmu: {work}")
    print(f"1. Otwórz plik prompty_chatgpt.txt i wygeneruj w ChatGPT {n} obrazów.")
    print(f"2. Zapisz je w tym folderze jako scene_01.png … scene_{n:02d}.png (może być też .jpg lub .webp).")
    print(f'3. Uruchom: python -m shorts_bot --assemble "{work}"')
    return work


def assemble_manual(cfg: Config, work: Path) -> Path:
    """Tryb ChatGPT, krok 2: montaż z obrazów wrzuconych ręcznie do folderu."""
    meta = work / "meta.json"
    if not meta.exists():
        raise RuntimeError(f"W folderze {work} nie ma meta.json. Podaj folder utworzony przez --chatgpt.")
    script = ShortScript.model_validate_json(meta.read_text(encoding="utf-8"))

    images, missing = [], []
    for i in range(1, len(script.scenes) + 1):
        found = [work / f"scene_{i:02d}{ext}" for ext in IMAGE_EXTS if (work / f"scene_{i:02d}{ext}").exists()]
        if found:
            images.append(found[0])
        else:
            missing.append(f"scene_{i:02d}")
    if missing:
        raise RuntimeError("Brakuje obrazów: " + ", ".join(missing))
    return _assemble(cfg, script, work, images)


def _assemble(cfg: Config, script: ShortScript, work: Path, images: list[Path]) -> Path:
    print(f"Nagrywam lektora ({cfg.voice_provider})…")
    voice_path = work / "voice.mp3"
    words = synthesize(script.narration, voice_path, cfg.voice_provider, cfg.voice, cfg.voice_rate)
    total = audio_duration(voice_path)

    print("Tworzę napisy…")
    subs_path = work / "subs.ass"
    write_ass(words, subs_path, cfg.subtitle_font, cfg.width, cfg.height, cfg.subtitle_mode)

    print("Montuję wideo…")
    video_path = work / "video.mp4"
    render(work, images, scene_durations(script, words, total), voice_path, subs_path,
           video_path, cfg.music_dir, cfg.fonts_dir, cfg.music_volume, cfg.width, cfg.height, cfg.fps)

    for tmp in list(work.glob("clip_*.mp4")) + [work / "slides.mp4", work / "clips.txt"]:
        tmp.unlink(missing_ok=True)

    hashtags = " ".join(f"#{h.lstrip('#')}" for h in script.hashtags)
    (work / "opis.txt").write_text(
        f"TYTUŁ:\n{script.title}\n\nOPIS:\n{script.description}\n\n{hashtags}\n\n"
        f"SCENARIUSZ:\n{script.narration}\n", encoding="utf-8")

    print(f"Gotowe ({total:.0f} s): {video_path}")
    return video_path
