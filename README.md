# Bot do Shorts: „W tym mieście…”

Bot generuje gotowe filmy pionowe (9:16, ok. 30–45 s) w stylu animacji z gier typu Roblox: nocne miasteczko, tajemnicza zasada, szybkie cięcia i duże kolorowe napisy słowo po słowie, na YouTube Shorts, TikToka i Instagram Reels:

1. **Scenariusz:** Claude API (model Haiku 5.5) pisze nowy odcinek i pilnuje, żeby pomysły się nie powtarzały.
2. **Obrazy:** FLUX schnell na Replicate, ok. 0,003 $ za obraz (8–12 obrazów na film).
3. **Lektor:** Edge TTS, darmowy, z polskim głosem.
4. **Napisy:** jedno duże słowo naraz, na zmianę żółte, turkusowe i zielone, z czarnym obrysem.
5. **Montaż:** FFmpeg, z powolnym zbliżeniem kadrów i opcjonalną muzyką w tle.

Każdy film trafia do osobnego folderu w `output/` razem z plikiem `opis.txt` (tytuł, opis, hashtagi). Przed publikacją go obejrzyj i zatwierdź.

Szacunkowy koszt: **ok. 0,03–0,10 $ za film**.

## Instalacja (jednorazowo)

1. Zainstaluj **Python 3.10+**: https://www.python.org/downloads/ (na Windowsie zaznacz „Add Python to PATH”).
2. Zainstaluj **FFmpeg**:
   - Windows: `winget install Gyan.FFmpeg`
   - macOS: `brew install ffmpeg`
   - Linux: `sudo apt install ffmpeg`
3. W folderze projektu uruchom:
   ```
   python -m venv .venv
   .venv\Scripts\activate          (Windows)
   source .venv/bin/activate       (macOS/Linux)
   pip install -r requirements.txt
   ```
4. Skopiuj plik `.env.example` jako `.env` i wpisz klucze:
   - `ANTHROPIC_API_KEY`: utwórz go na https://platform.claude.com (płatność osobno od subskrypcji Claude).
   - `REPLICATE_API_TOKEN`: utwórz go na https://replicate.com.
5. Pobierz czcionkę **Bangers** (https://fonts.google.com/specimen/Bangers, przycisk „Get font” → „Download all”) i wrzuć plik `Bangers-Regular.ttf` do `assets/fonts/`. Ma polskie znaki. Bez niej napisy użyją zwykłej czcionki.
6. Opcjonalnie wrzuć muzykę bez praw autorskich (`.mp3`) do `assets/music/`, np. z YouTube Audio Library. Bot losuje jeden utwór na film.

## Użycie

```
python -m shorts_bot --demo                 # test bez kluczy: zastępcze obrazy, bez głosu
python -m shorts_bot --sample               # gotowy scenariusz, prawdziwe obrazy i lektor (bez klucza Claude)
python -m shorts_bot                        # jeden prawdziwy film
python -m shorts_bot --count 3              # trzy filmy
python -m shorts_bot --topic "zegar"        # odcinek z podanym motywem
```

## Ustawienia (.env)

| Zmienna | Domyślnie | Opis |
|---|---|---|
| `CLAUDE_MODEL` | `claude-haiku-5-5` | model do scenariuszy |
| `IMAGE_PROVIDER` | `replicate` | `replicate` albo `placeholder` (obrazki testowe) |
| `VOICE_PROVIDER` | `edge` | `edge` albo `silent` (cisza, do testów) |
| `VOICE` | `pl-PL-MarekNeural` | głos lektora, np. `pl-PL-ZofiaNeural` |
| `VOICE_RATE` | `+8%` | tempo mowy |
| `SUBTITLE_FONT` | `Bangers` | czcionka napisów (plik w `assets/fonts/`) |
| `SUBTITLE_MODE` | `word` | `word`: jedno słowo naraz, `group`: po 3 słowa |
| `IMAGE_STYLE` | styl Roblox, noc | opis stylu obrazów po angielsku, dopisywany do każdej sceny |
| `MUSIC_VOLUME` | `0.12` | głośność muzyki w tle |

## Historia

Plik `data/history.json` zapisuje wygenerowane odcinki. Dzięki temu bot nie powtarza pomysłów na miasto.

## Etap 2 (jeszcze nie zrobiony)

Automatyczna publikacja na YouTube, TikToku i Instagramie przez ich oficjalne API.
