from __future__ import annotations

import io
import os
import time
from pathlib import Path

from dotenv import load_dotenv
from google import genai
from google.genai import types
from PIL import Image


def _load_env() -> None:
    load_dotenv(Path(__file__).parent.parent / ".env")


def _gemini_client() -> genai.Client:
    _load_env()
    key = os.environ.get("GEMINI_API_KEY", "")
    if not key:
        raise ValueError("GEMINI_API_KEY not set in .env")
    return genai.Client(api_key=key)


SCENE_TEMPLATES = [
    "Ultra-realistic photo of a parking ticket on a car windshield with the text '{text}' printed clearly on the ticket. Natural daylight, shallow depth of field, street background slightly blurred.",
    "Ultra-realistic photo of a handwritten note on a coffee shop napkin with '{text}' written in neat handwriting. Warm cafe lighting, coffee cup visible in background, bokeh effect.",
    "Ultra-realistic photo of a yellow sticky note on a laptop screen with '{text}' written in black marker. Clean desk, shallow focus, professional workspace.",
    "Ultra-realistic photo of a handwritten receipt on a restaurant table with '{text}' written across it. Warm restaurant lighting, fork and knife visible, atmospheric blur.",
    "Ultra-realistic photo of a note pinned to a cork board with '{text}' written on white paper. Warm indoor lighting, other pins visible around it, sharp focus on text.",
    "Ultra-realistic photo of a crumpled piece of paper on a park bench with '{text}' written on it. Soft natural daylight, grass and trees blurred in background, cinematic.",
]

SIGN_TEMPLATES = [
    "Ultra-realistic cinematic photo of a Times Square digital billboard at night displaying only the text '{text}' in large bold white letters. Glowing neon reflections on wet pavement, crowds below.",
    "Ultra-realistic photo of a London bus stop advertisement poster showing only the text '{text}' in large typography. Overcast British sky, red double-decker bus slightly blurred in background.",
    "Ultra-realistic photo of a highway roadside billboard against a golden sunset sky displaying the text '{text}' in bold black letters on white background. Open road perspective.",
    "Ultra-realistic photo of a neon shop window sign glowing with the text '{text}'. Night street, reflections on glass, warm atmospheric glow.",
    "Ultra-realistic photo of a classic movie theater marquee with '{text}' spelled out in individual black letters. Vintage architecture, street-level perspective, cinematic lighting.",
    "Ultra-realistic photo of a chalkboard sign outside a cozy cafe with '{text}' written in white chalk. Cobblestone street, warm window light spilling out.",
]

# Image generation model cascade (in order of preference)
IMAGE_MODELS_GENERATE_CONTENT = [
    "gemini-2.5-flash-image",
    "gemini-3.1-flash-image-preview",
    "gemini-3-pro-image-preview",
]

IMAGE_MODELS_GENERATE_IMAGES = [
    "imagen-4.0-fast-generate-001",
    "imagen-4.0-generate-001",
]


def _truncate_hook(hook: str, max_chars: int = 80) -> str:
    first_line = hook.split("\n")[0].strip()
    if len(first_line) > max_chars:
        return first_line[:max_chars - 1] + "…"
    return first_line


def _try_generate_content(client: genai.Client, prompt: str) -> bytes | None:
    """Try image generation via generate_content (Gemini image models)."""
    for model in IMAGE_MODELS_GENERATE_CONTENT:
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(
                    response_modalities=["IMAGE"],
                ),
            )
            for part in response.candidates[0].content.parts:
                if part.inline_data and part.inline_data.data:
                    print(f"Image generated with {model}")
                    return part.inline_data.data
        except Exception as e:
            msg = str(e)
            if "429" in msg or "quota" in msg.lower():
                print(f"{model} quota hit, trying next…")
            else:
                print(f"{model} failed: {msg[:120]}")
    return None


def _try_generate_images(client: genai.Client, prompt: str) -> bytes | None:
    """Try image generation via generate_images (Imagen models)."""
    for model in IMAGE_MODELS_GENERATE_IMAGES:
        try:
            response = client.models.generate_images(
                model=model,
                prompt=prompt,
                config=types.GenerateImagesConfig(
                    number_of_images=1,
                    aspect_ratio="16:9",
                ),
            )
            if response.generated_images:
                print(f"Image generated with {model}")
                return response.generated_images[0].image.image_bytes
        except Exception as e:
            msg = str(e)
            if "429" in msg or "quota" in msg.lower():
                print(f"{model} quota hit, trying next…")
            else:
                print(f"{model} failed: {msg[:120]}")
    return None


def generate_image(post: dict, index: int) -> str | None:
    """Generate a realistic photo for a post. Returns saved filename or None."""
    client = _gemini_client()

    hook = _truncate_hook(post.get("hook", ""))
    if not hook:
        return None

    if index % 2 == 0:
        template = SCENE_TEMPLATES[index % len(SCENE_TEMPLATES)]
    else:
        template = SIGN_TEMPLATES[index % len(SIGN_TEMPLATES)]

    prompt = template.format(text=hook)

    # Try Gemini image models first, then Imagen
    raw_bytes = _try_generate_content(client, prompt)
    if raw_bytes is None:
        time.sleep(2)
        raw_bytes = _try_generate_images(client, prompt)

    if raw_bytes is None:
        return _generate_fallback_image(post, index)

    try:
        img = Image.open(io.BytesIO(raw_bytes))
        img = img.resize((1200, 627), Image.LANCZOS)

        output_dir = Path(__file__).parent.parent / "output" / "images"
        output_dir.mkdir(parents=True, exist_ok=True)

        day = post.get("day", f"post{index}").replace(" ", "_").lower()
        filename = f"post_{index + 1}_{day}.png"
        filepath = output_dir / filename
        img.save(filepath, "PNG")
        return filename
    except Exception as e:
        print(f"Image save failed for post {index + 1}: {e}")
        return None


def _generate_fallback_image(post: dict, index: int) -> str | None:
    """Generate a clean text-on-gradient image using PIL when API is unavailable."""
    try:
        from PIL import ImageDraw, ImageFont
        import math

        hook = _truncate_hook(post.get("hook", "No hook"), max_chars=100)
        day = post.get("day", f"post{index}").replace(" ", "_").lower()

        W, H = 1200, 627
        img = Image.new("RGB", (W, H))
        pixels = img.load()

        # Color palettes per post index
        palettes = [
            ((15, 23, 42), (30, 58, 138)),    # dark navy
            ((20, 20, 20), (39, 39, 42)),      # dark zinc
            ((7, 89, 133), (14, 116, 144)),    # teal
            ((67, 20, 7), (124, 45, 18)),      # burnt orange
            ((22, 78, 99), (21, 128, 61)),     # teal-to-green
        ]
        c1, c2 = palettes[index % len(palettes)]

        for y in range(H):
            t = y / H
            r = int(c1[0] + (c2[0] - c1[0]) * t)
            g = int(c1[1] + (c2[1] - c1[1]) * t)
            b = int(c1[2] + (c2[2] - c1[2]) * t)
            for x in range(W):
                pixels[x, y] = (r, g, b)

        draw = ImageDraw.Draw(img)

        # Try to use a system font, fall back to default
        font_large = None
        font_small = None
        font_paths = [
            "/System/Library/Fonts/Helvetica.ttc",
            "/System/Library/Fonts/Arial.ttf",
            "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        ]
        for fp in font_paths:
            if Path(fp).exists():
                try:
                    font_large = ImageFont.truetype(fp, 52)
                    font_small = ImageFont.truetype(fp, 22)
                    break
                except Exception:
                    pass
        if font_large is None:
            font_large = ImageFont.load_default()
            font_small = font_large

        # Wrap text
        words = hook.split()
        lines, current = [], ""
        for word in words:
            test = (current + " " + word).strip()
            bbox = draw.textbbox((0, 0), test, font=font_large)
            if bbox[2] - bbox[0] > W - 120:
                if current:
                    lines.append(current)
                current = word
            else:
                current = test
        if current:
            lines.append(current)

        line_h = 64
        total_h = len(lines) * line_h
        y_start = (H - total_h) // 2 - 20

        for i, line in enumerate(lines):
            bbox = draw.textbbox((0, 0), line, font=font_large)
            text_w = bbox[2] - bbox[0]
            x = (W - text_w) // 2
            y = y_start + i * line_h
            # Shadow
            draw.text((x + 2, y + 2), line, font=font_large, fill=(0, 0, 0, 100))
            draw.text((x, y), line, font=font_large, fill=(255, 255, 255))

        # Format badge bottom-right
        fmt = post.get("format", "").upper()
        if fmt and font_small:
            draw.text((W - 180, H - 44), fmt, font=font_small, fill=(255, 255, 255, 160))

        output_dir = Path(__file__).parent.parent / "output" / "images"
        output_dir.mkdir(parents=True, exist_ok=True)
        filename = f"post_{index + 1}_{day}.png"
        img.save(output_dir / filename, "PNG")
        print(f"Fallback image generated for post {index + 1}")
        return filename
    except Exception as e:
        print(f"Fallback image failed: {e}")
        return None


def generate_all_images(posts: list[dict]) -> list[str | None]:
    """Generate images for all posts. Returns list of filenames (or None)."""
    results = []
    for i, post in enumerate(posts):
        filename = generate_image(post, i)
        results.append(filename)
    return results
