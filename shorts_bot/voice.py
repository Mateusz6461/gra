"""Lektor: darmowy Edge TTS (z czasami słów do napisów) albo cisza do testów."""

import asyncio
import os
import re
import subprocess
from dataclasses import dataclass
from pathlib import Path


@dataclass
class Word:
    text: str
    start: float  # sekundy
    end: float


def synthesize(text: str, out_path: Path, provider: str, voice: str, rate: str) -> list[Word]:
    if provider == "edge":
        return asyncio.run(_edge(text, out_path, voice, rate))
    if provider == "silent":
        return _silent(text, out_path)
    raise ValueError(f"Nieznany VOICE_PROVIDER: {provider}")


async def _edge(text: str, out_path: Path, voice: str, rate: str) -> list[Word]:
    import edge_tts

    # Obsługa sieci firmowych/serwerów z proxy (zmienna HTTPS_PROXY).
    proxy = os.getenv("HTTPS_PROXY") or os.getenv("https_proxy") or None
    communicate = edge_tts.Communicate(text, voice, rate=rate, boundary="WordBoundary", proxy=proxy)
    words: list[Word] = []
    with open(out_path, "wb") as f:
        async for chunk in communicate.stream():
            if chunk["type"] == "audio":
                f.write(chunk["data"])
            elif chunk["type"] == "WordBoundary":
                start = chunk["offset"] / 10_000_000
                words.append(Word(chunk["text"], start, start + chunk["duration"] / 10_000_000))
    if not words:
        raise RuntimeError("Edge TTS nie zwrócił czasów słów.")
    return words


def _silent(text: str, out_path: Path) -> list[Word]:
    """Cisza o długości zbliżonej do czytania tekstu, z szacowanymi czasami słów."""
    words, t = [], 0.3
    for token in re.findall(r"\S+", text):
        duration = 0.12 + 0.055 * len(token)
        words.append(Word(token.strip(".,!?:;„”\"…"), t, t + duration))
        t += duration + (0.35 if token[-1] in ".!?" else 0.06)
    total = t + 0.5
    subprocess.run(
        ["ffmpeg", "-y", "-loglevel", "error", "-f", "lavfi", "-i",
         "anullsrc=r=24000:cl=mono", "-t", f"{total:.2f}", "-q:a", "9", str(out_path)],
        check=True,
    )
    return words
