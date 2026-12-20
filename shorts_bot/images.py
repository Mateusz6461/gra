"""Obrazy do scen: Replicate (FLUX schnell) albo lokalne obrazki zastępcze do testów."""

import random
import textwrap
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

REPLICATE_URL = "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions"


def generate_images(prompts: list[str], out_dir: Path, provider: str, token: str,
                    style: str, width: int, height: int) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Wspólny seed dla całego filmu daje bardziej spójny styl kadrów.
    seed = random.randint(1, 2**31 - 1)
    paths = []
    for i, prompt in enumerate(prompts, start=1):
        path = out_dir / f"scene_{i:02d}.png"
        if provider == "replicate":
            _replicate(f"{prompt}. {style}", path, token, seed)
        elif provider == "placeholder":
            _placeholder(f"Scena {i}", prompt, path, width, height, seed + i)
        else:
            raise ValueError(f"Nieznany IMAGE_PROVIDER: {provider}")
        paths.append(path)
    return paths


def _replicate(prompt: str, path: Path, token: str, seed: int) -> None:
    if not token:
        raise RuntimeError("Brak REPLICATE_API_TOKEN w pliku .env.")
    resp = requests.post(
        REPLICATE_URL,
        headers={"Authorization": f"Bearer {token}", "Prefer": "wait"},
        json={"input": {
            "prompt": prompt,
            "aspect_ratio": "9:16",
            "output_format": "png",
            "seed": seed,
            "disable_safety_checker": False,
        }},
        timeout=120,
    )
    resp.raise_for_status()
    data = resp.json()
    if data.get("status") not in ("succeeded", None) or not data.get("output"):
        raise RuntimeError(f"Replicate nie zwrócił obrazu: {data.get('error') or data.get('status')}")
    output = data["output"]
    url = output[0] if isinstance(output, list) else output
    img = requests.get(url, timeout=120)
    img.raise_for_status()
    path.write_bytes(img.content)


def _placeholder(label: str, prompt: str, path: Path, width: int, height: int, seed: int) -> None:
    """Nocny gradient z numerem sceny i opisem kadru, który wygenerowałby model."""
    rng = random.Random(seed)
    top = (rng.randint(5, 20), rng.randint(5, 25), rng.randint(30, 60))
    bottom = (rng.randint(60, 120), rng.randint(10, 40), rng.randint(20, 60))
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)],
                  fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 90)
        small = ImageFont.truetype("DejaVuSans.ttf", 40)
    except OSError:
        font = small = ImageFont.load_default()
    draw.text((width / 2, height * 0.18), label, fill="white", font=font, anchor="mm")
    lines = textwrap.wrap(prompt, 38)[:8]
    draw.multiline_text((width / 2, height * 0.28), "\n".join(lines), fill=(200, 200, 220),
                        font=small, anchor="ma", align="center", spacing=12)
    img.save(path)
