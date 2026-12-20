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
w niszy „W tym mieście każdy ma…”. Piszesz po polsku, krótkimi zdaniami, do czytania przez lektora.

Struktura każdego filmu (łącznie 90–130 słów, ok. 35–50 sekund):
1. Hak: pierwsze zdanie zawsze zaczyna się od „W tym mieście każdy ma…” i przedstawia niezwykłą cechę.
2. Zasady świata: 2–3 zdania o tym, jak ta cecha zmienia codzienne życie ludzi.
3. Wyjątek: narrator (pierwsza osoba) jest inny („Ale moja…”, „Oprócz mnie…”).
4. Zwrot akcji, który rodzi pytanie bez odpowiedzi.
5. Urwanie w napięciu i ostatnie zdanie „Część druga jutro.”

Zasady:
- Bez przemocy graficznej, bez treści dla dorosłych, bez prawdziwych osób i marek.
- Podziel tekst na 5–8 scen. Każda scena to 1–2 zdania narracji.
- image_prompt każdej sceny pisz PO ANGIELSKU: konkretny opis kadru (postać, miejsce, światło), \
spójny bohater i miasto we wszystkich scenach, bez tekstu i napisów na obrazie.
- title: krótki, intrygujący tytuł po polsku (maks. 60 znaków).
- description: 1–2 zdania po polsku zachęcające do obserwowania serii.
- hashtags: 5–8 hashtagów bez znaku #, np. shorts, historia, fantasy.
- city_rule: jednym zdaniem, czym jest niezwykła cecha (do pilnowania, żeby się nie powtarzać)."""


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
    style = "a young man in a rainy neon city at night"
    lines = [
        ("W tym mieście każdy ma nad głową liczbę. To liczba dni, które mu zostały.",
         f"{style}, glowing numbers floating above people's heads on a crowded street"),
        ("Ludzie planują według niej całe życie. Śluby, kredyty, pożegnania.",
         "people in a city square looking up at glowing numbers above each other, cinematic"),
        ("Moja liczba od dwudziestu lat pokazuje zero. Codziennie.",
         f"{style}, a glowing zero above his head, people staring at him"),
        ("Lekarze nie umieją tego wyjaśnić.",
         "a confused doctor in a dim hospital room looking at the young man, cinematic"),
        ("Aż wczoraj w metrze zobaczyłem dziewczynę, której liczba też pokazywała zero.",
         "a young woman on a subway train with a glowing zero above her head, moody light"),
        ("Spojrzała na mnie i szepnęła: Ty też to widzisz? To nie jest licznik dni. Część druga jutro.",
         "close-up of the young woman whispering, subway lights, mysterious atmosphere"),
    ]
    return ShortScript(
        city_rule="Każdy ma nad głową liczbę dni, które mu zostały.",
        title="W tym mieście każdy widzi, ile mu zostało",
        scenes=[Scene(narration=n, image_prompt=p) for n, p in lines],
        description="Moja liczba zawsze pokazuje zero. Obserwuj, żeby zobaczyć część drugą.",
        hashtags=["shorts", "historia", "fantasy", "wtymmiescie", "opowiesc"],
    )
