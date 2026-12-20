"""Uruchamianie: python -m shorts_bot [--count N] [--topic "..."] [--demo]"""

import argparse
import shutil
import sys

from .config import load_config
from pathlib import Path

from .pipeline import assemble_manual, make_short, prepare_manual


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="shorts_bot",
        description="Generuje filmy pionowe w niszy „W tym mieście…”.")
    parser.add_argument("--count", type=int, default=1, help="ile filmów wygenerować (domyślnie 1)")
    parser.add_argument("--topic", help="opcjonalny motyw odcinka, np. 'pamięć' albo 'kolory'")
    parser.add_argument("--demo", action="store_true",
                        help="test bez kluczy i internetu: przykładowy scenariusz, zastępcze obrazy, cisza")
    parser.add_argument("--sample", action="store_true",
                        help="przykładowy scenariusz (bez Claude API), ale prawdziwe obrazy i lektor")
    parser.add_argument("--chatgpt", action="store_true",
                        help="krok 1 trybu ChatGPT: scenariusz i prompty do ręcznego wygenerowania obrazów")
    parser.add_argument("--assemble", metavar="FOLDER",
                        help="krok 2 trybu ChatGPT: montaż filmu z obrazów wrzuconych do folderu")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Brak FFmpeg. Zainstaluj go (instrukcja w README.md) i spróbuj ponownie.")
        return 1

    cfg = load_config(demo=args.demo)
    try:
        if args.assemble:
            assemble_manual(cfg, Path(args.assemble))
            return 0
        if args.chatgpt:
            prepare_manual(cfg, topic=args.topic, sample=args.sample)
            return 0
    except Exception as exc:
        print(f"Błąd: {exc}")
        return 1

    failed = 0
    for i in range(args.count):
        if args.count > 1:
            print(f"\n=== Film {i + 1}/{args.count} ===")
        try:
            make_short(cfg, demo=args.demo, topic=args.topic, sample=args.sample)
        except Exception as exc:  # jeden nieudany film nie zatrzymuje pozostałych
            failed += 1
            print(f"Błąd: {exc}")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
