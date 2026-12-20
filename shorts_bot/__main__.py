"""Uruchamianie: python -m shorts_bot [--count N] [--topic "..."] [--demo]"""

import argparse
import shutil
import sys

from .config import load_config
from .pipeline import make_short


def main() -> int:
    parser = argparse.ArgumentParser(
        prog="shorts_bot",
        description="Generuje filmy pionowe w niszy „W tym mieście każdy ma…”.")
    parser.add_argument("--count", type=int, default=1, help="ile filmów wygenerować (domyślnie 1)")
    parser.add_argument("--topic", help="opcjonalny motyw odcinka, np. 'pamięć' albo 'kolory'")
    parser.add_argument("--demo", action="store_true",
                        help="test bez kluczy i internetu: przykładowy scenariusz, zastępcze obrazy, cisza")
    parser.add_argument("--sample", action="store_true",
                        help="przykładowy scenariusz (bez Claude API), ale prawdziwe obrazy i lektor")
    args = parser.parse_args()

    if not shutil.which("ffmpeg") or not shutil.which("ffprobe"):
        print("Brak FFmpeg. Zainstaluj go (instrukcja w README.md) i spróbuj ponownie.")
        return 1

    cfg = load_config(demo=args.demo)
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
