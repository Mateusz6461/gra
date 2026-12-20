"""Napisy ASS w stylu Shorts.

Tryb "word": jedno duże słowo naraz w kolorach (żółty, turkusowy, zielony) z efektem „pop”.
Tryb "group": po 3 słowa, aktualne słowo podświetlone na żółto.
"""

from pathlib import Path

from .voice import Word

WORDS_PER_GROUP = 3
SENTENCE_PAUSE = 0.25  # sekundy ciszy, po których zaczyna się nowa grupa
HIGHLIGHT = r"{\c&H0000FFFF&}"  # żółty (format BGR)
NORMAL = r"{\c&H00FFFFFF&}"     # biały
WORD_COLORS = ["&H0000FFFF&", "&H00FFFF00&", "&H0000FF66&"]  # żółty, turkusowy, zielony
POP = r"{\fscx125\fscy125\t(0,90,\fscx100\fscy100)}"


def _ts(seconds: float) -> str:
    cs = max(0, round(seconds * 100))
    h, cs = divmod(cs, 360000)
    m, cs = divmod(cs, 6000)
    s, cs = divmod(cs, 100)
    return f"{h}:{m:02d}:{s:02d}.{cs:02d}"


def _clean(text: str) -> str:
    return text.replace("{", "").replace("}", "").replace("\\", "").upper()


def _header(font: str, size: int, width: int, height: int) -> str:
    return f"""[Script Info]
ScriptType: v4.00+
PlayResX: {width}
PlayResY: {height}
WrapStyle: 0

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font},{size},&H00FFFFFF,&H00FFFFFF,&H00000000,&H96000000,-1,0,0,0,100,100,0,0,1,8,4,5,60,60,0,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""


def _dialogue(start: float, end: float, pos: str, text: str) -> str:
    return f"Dialogue: 0,{_ts(start)},{_ts(max(end, start + 0.05))},Default,,0,0,0,,{pos}{text}"


def write_ass(words: list[Word], path: Path, font: str, width: int, height: int,
              mode: str = "word") -> None:
    if mode == "word":
        body = _single_words(words, width, height)
        size = 120
    else:
        body = _groups(words, width, height)
        size = 86
    path.write_text(_header(font, size, width, height) + "\n".join(body) + "\n", encoding="utf-8")


def _single_words(words: list[Word], width: int, height: int) -> list[str]:
    pos = r"{\pos(%d,%d)}" % (width // 2, int(height * 0.47))
    lines = []
    for i, word in enumerate(words):
        nxt = words[i + 1].start if i + 1 < len(words) else None
        end = nxt if nxt is not None and nxt - word.end < 0.6 else word.end + 0.3
        color = r"{\c%s}" % WORD_COLORS[i % len(WORD_COLORS)]
        lines.append(_dialogue(word.start, end, pos, POP + color + _clean(word.text)))
    return lines


def _groups(words: list[Word], width: int, height: int) -> list[str]:
    groups: list[list[Word]] = []
    for word in words:
        # Nowa grupa po 3 słowach albo po pauzie lektora (koniec zdania).
        if not groups or len(groups[-1]) >= WORDS_PER_GROUP or word.start - groups[-1][-1].end > SENTENCE_PAUSE:
            groups.append([])
        groups[-1].append(word)

    # Napisy nieco poniżej środka kadru, jak w typowych Shorts.
    pos = r"{\pos(%d,%d)}" % (width // 2, int(height * 0.62))
    lines = []
    for g_idx, group in enumerate(groups):
        next_start = groups[g_idx + 1][0].start if g_idx + 1 < len(groups) else None
        for w_idx, word in enumerate(group):
            if w_idx + 1 < len(group):
                end = group[w_idx + 1].start
            else:
                end = min(next_start, word.end + 0.6) if next_start is not None else word.end + 0.6
            parts = [(HIGHLIGHT if i == w_idx else NORMAL) + _clean(w.text) for i, w in enumerate(group)]
            lines.append(_dialogue(word.start, end, pos, " ".join(parts)))
    return lines
