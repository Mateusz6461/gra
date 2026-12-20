"""Generowanie scenariusza w formacie „W tym mieście każdy ma…” przez Claude API."""

import anthropic
from pydantic import BaseModel


class Scene(BaseModel):
    narration: str
    image_prompt: str


class ShortScript(BaseModel):
    city_rule: str
    title: str
    scenes: list[Scene]
    description: str
    hashtags: list[str]

    @property
    def narration(self) -> str:
        return " ".join(s.narration.strip() for s in self.scenes)


SYSTEM_PROMPT = """Jesteś scenarzystą viralowych filmów pionowych (YouTube Shorts, TikTok, Reels) \
w niszy „W tym mieście…”: krótkich, tajemniczych historii animowanych w stylu gier typu Roblox. \
Piszesz po polsku, bardzo krótkimi zdaniami, do czytania przez lektora. Klimat: nocne miasteczko, \
zagadka, lekki dreszczyk grozy dla nastolatków.

Struktura każdego filmu (łącznie 80–120 słów, ok. 30–45 sekund):
1. Hak: pierwsze zdanie zaczyna się od „W tym mieście…” i przedstawia jedną dziwną zasadę \
(np. „W tym mieście zegar ma jeszcze jedną godzinę.”, „W tym mieście każdy ma…”).
2. Zasady świata: 2–3 zdania o tym, co się wtedy dzieje i czego nie wolno robić.
3. Narrator (pierwsza osoba) łamie zasadę albo zauważa coś, czego nie powinien.
4. Zwrot akcji, który rodzi pytanie bez odpowiedzi.
5. Urwanie w napięciu i ostatnie zdanie „Część druga jutro.”

Zasady:
- Bez krwi, przemocy graficznej, treści dla dorosłych, prawdziwych osób i marek.
- Podziel tekst na 8–12 scen. Każda scena to JEDNO krótkie zdanie (szybkie cięcia co ok. 3 sekundy).
- image_prompt każdej sceny pisz PO ANGIELSKU: konkretny kadr (kto, co robi, gdzie, z jakiej \
perspektywy, światło). Ten sam bohater i to samo miasteczko we wszystkich scenach. \
Bez tekstu i napisów na obrazie (cyfry zegara wolno opisać, np. „red digital clock showing 3:59”).
- title: krótki, intrygujący tytuł po polsku (maks. 60 znaków).
- description: 1 zdanie po polsku, np. pierwsze zdanie historii z wielokropkiem.
- hashtags: 5–8 hashtagów bez znaku #, w tym wtymmiescie, robloxanimation, dlaciebie.
- city_rule: jednym zdaniem, czym jest dziwna zasada (do pilnowania, żeby się nie powtarzać)."""


def write_script(model: str, used_rules: list[str], topic: str | None = None) -> ShortScript:
    client = anthropic.Anthropic()

    request = "Napisz scenariusz nowego odcinka."
    if topic:
        request += f"\nMotyw przewodni podany przez autora kanału: {topic}"
    if used_rules:
        recent = "\n".join(f"- {r}" for r in used_rules[-50:])
        request += f"\nTe cechy miasta już były, wymyśl coś zupełnie innego:\n{recent}"

    response = client.messages.parse(
        model=model,
        max_tokens=16000,
        system=SYSTEM_PROMPT,
        messages=[{"role": "user", "content": request}],
        output_format=ShortScript,
    )
    if response.stop_reason == "refusal":
        raise RuntimeError("Model odmówił napisania scenariusza. Spróbuj z innym motywem (--topic).")
    script = response.parsed_output
    if script is None or not script.scenes:
        raise RuntimeError(f"Nie udało się odczytać scenariusza (stop_reason={response.stop_reason}).")
    return script


def demo_script() -> ShortScript:
    """Przykładowy scenariusz do trybu demo (bez Claude API)."""
    hero = "a blocky boy with brown hair in purple pajamas"
    lines = [
        ("W tym mieście zegar ma jeszcze jedną godzinę.",
         "aerial view of a small town at night, glowing red digital clocks on every house showing 3:59"),
        ("Codziennie o trzeciej pięćdziesiąt dziewięć wszyscy muszą już spać.",
         f"{hero} lying in bed, red alarm clock on the nightstand"),
        ("Bo wtedy wybija dodatkowa minuta.",
         "huge red digital clock filling the frame showing 3:59, dark room"),
        ("Syreny wyją, a światła w domach gasną.",
         "a tall siren pole with glowing sound waves above dark houses at night"),
        ("Tej nocy usłyszałem nocny autobus.",
         "an empty bus stop at night, headlights of a bus approaching through fog"),
        ("Pod oknem stała dziewczynka bez oczu.",
         "a pale blocky girl with long black hair standing outside a house window at night"),
        ("Spojrzała prosto na mnie.",
         "close-up of the pale girl with black hair and a blank face, dark forest behind"),
        ("Zamknąłem okno, ale ona dalej tam była.",
         f"{hero} closing a window with plaid curtains, scared expression"),
        ("Zegar znowu pokazał trzecią pięćdziesiąt dziewięć. Część druga jutro.",
         "red digital clock showing 3:59 glowing in a dark bedroom"),
    ]
    return ShortScript(
        city_rule="Zegar ma dodatkową minutę o 3:59, podczas której wszyscy muszą spać.",
        title="W tym mieście zegar ma jeszcze jedną godzinę",
        scenes=[Scene(narration=n, image_prompt=p) for n, p in lines],
        description="W tym mieście zegar ma jeszcze jedną godzinę…",
        hashtags=["wtymmiescie", "robloxanimation", "dlaciebie", "historia", "straszne", "shorts"],
    )
