"""
PIKACHU AI — Vertical Thumbnail & Cover Generator (Section 15)
Generates a colorful 1080x1920 vertical cover PNG with original cartoon characters
and large readable Telugu title.
"""
from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw, ImageFont

from ai.animation_generator import _draw_cartoon_character
from app.config import STORAGE_DIR


def generate_thumbnail(
    story_id: str,
    title_telugu: str,
    characters: list[str],
    font_path: str | None = None,
) -> dict[str, Any]:
    thumb_dir = STORAGE_DIR / "thumbnails"
    thumb_dir.mkdir(parents=True, exist_ok=True)
    out_path = thumb_dir / f"{story_id}_cover.png"

    w, h = 1080, 1920
    img = Image.new("RGBA", (w, h), (14, 24, 52, 255))
    draw = ImageDraw.Draw(img, "RGBA")

    # Bright cheerful sky-to-meadow gradient
    for y in range(h):
        t = y / (h - 1)
        r = int(95 + (255 - 95) * (1 - t) * 0.4)
        g = int(190 + (230 - 190) * (1 - t) * 0.4)
        b = int(255 - 80 * t)
        draw.line([(0, y), (w, y)], fill=(r, g, b, 255))

    # Sunburst + Hills
    draw.ellipse([760, 140, 1020, 400], fill=(255, 234, 96, 240))
    draw.ellipse([-200, 1180, 900, 1850], fill=(118, 210, 110, 255))
    draw.ellipse([220, 1240, 1340, 1920], fill=(76, 175, 80, 255))
    draw.rectangle([0, 1480, w, h], fill=(76, 175, 80, 255))

    # Draw up to 2 friendly cartoon characters
    for idx, cname in enumerate(characters[:2]):
        cx = 360 if len(characters) > 1 and idx == 0 else (720 if len(characters) > 1 else 540)
        cy = 1280
        scale = 1.65 if "elephant" in cname.lower() else 1.45
        _draw_cartoon_character(draw, cname, cx, cy, scale, t=0.5, action="happy", expression="happy")

    # Title Banner
    draw.rounded_rectangle([64, 220, w - 64, 540], radius=36, fill=(15, 23, 42, 225), outline=(255, 224, 51, 255), width=6)

    font = None
    candidate_fonts = [
        font_path,
        "C:/Windows/Fonts/Nirmala.ttc",
        "C:/Windows/Fonts/NirmalaS.ttf",
        "/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf",
    ]
    for cf in candidate_fonts:
        if cf and Path(cf).exists():
            try:
                font = ImageFont.truetype(cf, 68)
                break
            except Exception:
                continue

    if font:
        # Word-wrap Telugu title cleanly
        words = title_telugu.split()
        lines: list[str] = []
        curr = ""
        for word in words:
            test = f"{curr} {word}".strip()
            if len(test) <= 18:
                curr = test
            else:
                if curr:
                    lines.append(curr)
                curr = word
        if curr:
            lines.append(curr)

        y_text = 285 if len(lines) <= 2 else 255
        for line in lines[:3]:
            draw.text((w // 2, y_text), line, font=font, fill=(255, 230, 0, 255), anchor="mm")
            y_text += 90

    img.convert("RGB").save(out_path, "PNG")
    return {
        "story_id": story_id,
        "file_path": str(out_path),
        "width": w,
        "height": h,
        "format": "png",
        "note": "Custom Shorts thumbnails may not be selectable via YouTube API; cover saved locally for manual upload if needed.",
    }
