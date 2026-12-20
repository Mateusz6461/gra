"""Obrazy do scen: Replicate (FLUX schnell) albo lokalne obrazki zastępcze do testów."""

import random
from pathlib import Path

import requests
from PIL import Image, ImageDraw, ImageFont

STYLE_SUFFIX = (
    ", cinematic still, dark moody lighting, dramatic shadows, highly detailed, "
    "vertical composition, no text, no letters, no watermark"
)

REPLICATE_URL = "https://api.replicate.com/v1/models/black-forest-labs/flux-schnell/predictions"


def generate_images(prompts: list[str], out_dir: Path, provider: str, token: str,
                    width: int, height: int) -> list[Path]:
    out_dir.mkdir(parents=True, exist_ok=True)
    # Wspólny seed dla całego filmu daje bardziej spójny styl kadrów.
    seed = random.randint(1, 2**31 - 1)
    paths = []
    for i, prompt in enumerate(prompts, start=1):
        path = out_dir / f"scene_{i:02d}.png"
        if provider == "replicate":
            _replicate(prompt + STYLE_SUFFIX, path, token, seed)
        elif provider == "placeholder":
            _placeholder(f"Scena {i}", path, width, height, seed + i)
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


def _placeholder(label: str, path: Path, width: int, height: int, seed: int) -> None:
    rng = random.Random(seed)
    top = tuple(rng.randint(10, 60) for _ in range(3))
    bottom = tuple(rng.randint(60, 140) for _ in range(3))
    img = Image.new("RGB", (width, height))
    draw = ImageDraw.Draw(img)
    for y in range(height):
        t = y / height
        draw.line([(0, y), (width, y)],
                  fill=tuple(int(a + (b - a) * t) for a, b in zip(top, bottom)))
    try:
        font = ImageFont.truetype("DejaVuSans-Bold.ttf", 90)
    except OSError:
        font = ImageFont.load_default()
    draw.text((width / 2, height * 0.3), label, fill="white", font=font, anchor="mm")
    img.save(path)
