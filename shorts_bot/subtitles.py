"""Napisy ASS w stylu Shorts: po 3 słowa, aktualne słowo podświetlone na żółto."""

from pathlib import Path

from .voice import Word

WORDS_PER_GROUP = 3
SENTENCE_PAUSE = 0.25  # sekundy ciszy, po których zaczyna się nowa grupa
HIGHLIGHT = r"{\c&H0000FFFF&}"  # żółty (format BGR)
NORMAL = r"{\c&H00FFFFFF&}"     # biały


def _ts(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean(text: str) -> str:
    return text.replace("{", "").replace("}", "").replace("\\", "").upper()


def write_ass(words: list[Word], path: Path, font: str, width: int, height: int) -> None:
    header = f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},86,&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,6,3,5,80,80,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    lines = []
    groups: list[list[Word]] = []
    for word in words:
        # Nowa grupa po 3 słowach albo po pauzie lektora (koniec zdania).
        if not groups or len(groups[-1]) >= WORDS_PER_GROUP or word.start - groups[-1][-1].end > SENTENCE_PAUSE:
            groups.append([])
        groups[-1].append(word)
    for g_idx, group in enumerate(groups):
        next_start = groups[g_idx + 1][0].start if g_idx + 1 < len(groups) else None
        for w_idx, word in enumerate(group):
            start = word.start
            if w_idx + 1 < len(group):
                end = group[w_idx + 1].start
            else:
                end = min(next_start, word.end + 0.6) if next_start is not None else word.end + 0.6
            parts = [
                (HIGHLIGHT if i == w_idx else NORMAL) + _clean(w.text)
                for i, w in enumerate(group)
            ]
            # Napisy nieco poniżej środka kadru, jak w typowych Shorts.
            text = r"{\pos(%d,%d)}" % (width // 2, int(height * 0.62)) + " ".join(parts)
            lines.append(f"Dialogue: 0,{_ts(start)},{_ts(max(end, start + 0.05))},Default,,0,0,0,,{text}")
    path.write_text(header + "\n".join(lines) + "\n", encoding="utf-8")
