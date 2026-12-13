"""
PIKACHU AI — Original 2D Cartoon Character Generator (Section 8)
Generates original, non-copyrighted 2D cartoon character sheets (SVG + PNG)
with separate head, body, eyes, mouth, arms, and legs layers and expression variations.
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from PIL import Image, ImageDraw

from app.config import STORAGE_DIR

SPECIES_DEFAULTS: dict[str, dict[str, str]] = {
    "bunny": {"primary": "#FFF5E4", "secondary": "#FFB6C1", "accent": "#FF6B6B", "outline": "#4A3B32"},
    "baby_elephant": {"primary": "#8ECAE6", "secondary": "#BDE0FE", "accent": "#FFB703", "outline": "#2B3A42"},
    "little_monkey": {"primary": "#C68B59", "secondary": "#F3D5B5", "accent": "#FB8500", "outline": "#3D2616"},
    "friendly_lion": {"primary": "#FFD166", "secondary": "#F4A261", "accent": "#E76F51", "outline": "#5C3D2E"},
    "cute_puppy": {"primary": "#E9C46A", "secondary": "#FFF3B0", "accent": "#E76F51", "outline": "#4A3B32"},
    "kitten": {"primary": "#F8EDEB", "secondary": "#FEC5BB", "accent": "#FF758F", "outline": "#4A3B32"},
    "little_turtle": {"primary": "#80ED99", "secondary": "#57CC99", "accent": "#FFD166", "outline": "#1B4332"},
    "colorful_parrot": {"primary": "#52B788", "secondary": "#FFD166", "accent": "#EF476F", "outline": "#1B4332"},
    "magical_star_sprite": {"primary": "#FFE66D", "secondary": "#4ECDC4", "accent": "#FF6B6B", "outline": "#2B2D42"},
}


def build_character_svg(
    name: str,
    species: str,
    palette: dict[str, str],
    expression: str = "happy",
) -> str:
    p = palette.get("primary", "#FFF5E4")
    s = palette.get("secondary", "#FFB6C1")
    a = palette.get("accent", "#FF6B6B")
    o = palette.get("outline", "#3A2E28")

    ear_svg = ""
    extra_svg = ""
    if species == "bunny":
        ear_svg = (
            f'<ellipse cx="115" cy="58" rx="18" ry="48" fill="{p}" stroke="{o}" stroke-width="5"/>'
            f'<ellipse cx="115" cy="60" rx="9" ry="32" fill="{s}"/>'
            f'<ellipse cx="185" cy="58" rx="18" ry="48" fill="{p}" stroke="{o}" stroke-width="5"/>'
            f'<ellipse cx="185" cy="60" rx="9" ry="32" fill="{s}"/>'
        )
    elif species == "baby_elephant":
        ear_svg = (
            f'<ellipse cx="75" cy="130" rx="34" ry="46" fill="{s}" stroke="{o}" stroke-width="5"/>'
            f'<ellipse cx="225" cy="130" rx="34" ry="46" fill="{s}" stroke="{o}" stroke-width="5"/>'
        )
        extra_svg = (
            f'<path d="M 150 155 Q 155 198 182 192" fill="none" stroke="{p}" stroke-width="22" stroke-linecap="round"/>'
            f'<path d="M 150 155 Q 155 198 182 192" fill="none" stroke="{o}" stroke-width="4" stroke-linecap="round"/>'
        )
    elif species == "little_monkey":
        ear_svg = (
            f'<circle cx="78" cy="128" r="22" fill="{s}" stroke="{o}" stroke-width="5"/>'
            f'<circle cx="222" cy="128" r="22" fill="{s}" stroke="{o}" stroke-width="5"/>'
        )
    else:
        ear_svg = (
            f'<polygon points="95,95 110,48 135,88" fill="{s}" stroke="{o}" stroke-width="5"/>'
            f'<polygon points="205,95 190,48 165,88" fill="{s}" stroke="{o}" stroke-width="5"/>'
        )

    mouth_svg = f'<path d="M 134 166 Q 150 182 166 166" fill="none" stroke="{o}" stroke-width="5" stroke-linecap="round"/>'
    if expression == "sad":
        mouth_svg = f'<path d="M 134 176 Q 150 162 166 176" fill="none" stroke="{o}" stroke-width="5" stroke-linecap="round"/>'
    elif expression in ("talking", "excited", "surprised"):
        mouth_svg = f'<ellipse cx="150" cy="170" rx="12" ry="14" fill="{a}" stroke="{o}" stroke-width="4"/>'

    return f'''<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 300 360" width="300" height="360">
  <title>{name} ({species}) - Original PIKACHU AI Character</title>
  <g id="legs">
    <ellipse cx="122" cy="318" rx="22" ry="16" fill="{s}" stroke="{o}" stroke-width="5"/>
    <ellipse cx="178" cy="318" rx="22" ry="16" fill="{s}" stroke="{o}" stroke-width="5"/>
  </g>
  <g id="body">
    <ellipse cx="150" cy="248" rx="58" ry="66" fill="{p}" stroke="{o}" stroke-width="5"/>
    <ellipse cx="150" cy="256" rx="34" ry="42" fill="{s}" opacity="0.75"/>
  </g>
  <g id="arms">
    <ellipse cx="86" cy="242" rx="18" ry="34" transform="rotate(22 86 242)" fill="{p}" stroke="{o}" stroke-width="5"/>
    <ellipse cx="214" cy="242" rx="18" ry="34" transform="rotate(-22 214 242)" fill="{p}" stroke="{o}" stroke-width="5"/>
  </g>
  <g id="head">
    {ear_svg}
    <circle cx="150" cy="135" r="64" fill="{p}" stroke="{o}" stroke-width="5"/>
    <ellipse cx="110" cy="152" rx="11" ry="7" fill="{a}" opacity="0.45"/>
    <ellipse cx="190" cy="152" rx="11" ry="7" fill="{a}" opacity="0.45"/>
  </g>
  <g id="eyes">
    <circle cx="126" cy="126" r="13" fill="#FFFFFF" stroke="{o}" stroke-width="4"/>
    <circle cx="174" cy="126" r="13" fill="#FFFFFF" stroke="{o}" stroke-width="4"/>
    <circle cx="128" cy="126" r="7" fill="#1D2433"/>
    <circle cx="176" cy="126" r="7" fill="#1D2433"/>
    <circle cx="131" cy="122" r="2.8" fill="#FFFFFF"/>
    <circle cx="179" cy="122" r="2.8" fill="#FFFFFF"/>
  </g>
  <g id="mouth">
    {mouth_svg}
    {extra_svg}
  </g>
</svg>'''


def render_character_png(
    species: str,
    palette: dict[str, str],
    out_path: Path,
    size: tuple[int, int] = (420, 500),
) -> Path:
    """Render a crisp RGBA 2D cartoon reference PNG using Pillow."""
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    p = palette.get("primary", "#FFF5E4")
    s = palette.get("secondary", "#FFB6C1")
    a = palette.get("accent", "#FF6B6B")
    o = palette.get("outline", "#3A2E28")

    cx, cy = size[0] // 2, size[1] // 2
    # Legs
    draw.ellipse([cx - 56, cy + 140, cx - 8, cy + 178], fill=s, outline=o, width=5)
    draw.ellipse([cx + 8, cy + 140, cx + 56, cy + 178], fill=s, outline=o, width=5)
    # Body
    draw.ellipse([cx - 72, cy + 20, cx + 72, cy + 158], fill=p, outline=o, width=5)
    draw.ellipse([cx - 42, cy + 48, cx + 42, cy + 132], fill=s)
    # Arms
    draw.ellipse([cx - 102, cy + 40, cx - 58, cy + 110], fill=p, outline=o, width=5)
    draw.ellipse([cx + 58, cy + 40, cx + 102, cy + 110], fill=p, outline=o, width=5)
    # Ears
    if species == "bunny":
        draw.ellipse([cx - 56, cy - 195, cx - 18, cy - 80], fill=p, outline=o, width=5)
        draw.ellipse([cx - 46, cy - 178, cx - 28, cy - 95], fill=s)
        draw.ellipse([cx + 18, cy - 195, cx + 56, cy - 80], fill=p, outline=o, width=5)
        draw.ellipse([cx + 28, cy - 178, cx + 46, cy - 95], fill=s)
    elif species == "baby_elephant":
        draw.ellipse([cx - 125, cy - 100, cx - 45, cy + 10], fill=s, outline=o, width=5)
        draw.ellipse([cx + 45, cy - 100, cx + 125, cy + 10], fill=s, outline=o, width=5)
    # Head
    draw.ellipse([cx - 78, cy - 120, cx + 78, cy + 36], fill=p, outline=o, width=5)
    # Eyes
    draw.ellipse([cx - 45, cy - 68, cx - 15, cy - 36], fill="#FFFFFF", outline=o, width=4)
    draw.ellipse([cx + 15, cy - 68, cx + 45, cy - 36], fill="#FFFFFF", outline=o, width=4)
    draw.ellipse([cx - 36, cy - 58, cx - 20, cy - 42], fill="#1D2433")
    draw.ellipse([cx + 20, cy - 58, cx + 36, cy - 42], fill="#1D2433")
    # Cheeks
    draw.ellipse([cx - 58, cy - 32, cx - 34, cy - 18], fill=a)
    draw.ellipse([cx + 34, cy - 32, cx + 58, cy - 18], fill=a)
    # Smile
    draw.arc([cx - 22, cy - 26, cx + 22, cy + 6], start=10, end=170, fill=o, width=5)
    if species == "baby_elephant":
        draw.line([(cx, cy - 14), (cx + 10, cy + 28), (cx + 36, cy + 22)], fill=s, width=18)

    out_path.parent.mkdir(parents=True, exist_ok=True)
    img.save(out_path, "PNG")
    return out_path


def generate_character_bundle(
    name: str,
    name_telugu: str,
    species: str,
    personality: str = "kind, curious, cheerful",
    color_palette: dict[str, str] | None = None,
    generation_seed: int = 42,
) -> dict[str, Any]:
    char_dir = STORAGE_DIR / "characters"
    char_dir.mkdir(parents=True, exist_ok=True)

    palette = color_palette or SPECIES_DEFAULTS.get(species, SPECIES_DEFAULTS["bunny"])
    char_id = f"char_{species}_{uuid.uuid4().hex[:6]}"
    expressions = ["happy", "excited", "surprised", "thinking", "sad", "talking"]

    svg_paths: dict[str, str] = {}
    for expr in expressions:
        svg_content = build_character_svg(name, species, palette, expression=expr)
        svg_path = char_dir / f"{char_id}_{expr}.svg"
        svg_path.write_text(svg_content, encoding="utf-8")
        svg_paths[expr] = str(svg_path)

    ref_png = render_character_png(species, palette, char_dir / f"{char_id}_sheet.png")
    meta = {
        "character_id": char_id,
        "name": name,
        "name_telugu": name_telugu,
        "species": species,
        "personality": personality,
        "color_palette": palette,
        "generation_seed": generation_seed,
        "expressions": expressions,
        "svg_assets": svg_paths,
        "reference_image_path": str(ref_png),
        "license_info": "Original PIKACHU AI Procedural SVG Asset (Owned / Commercial-Safe)",
    }
    (char_dir / f"{char_id}_meta.json").write_text(json.dumps(meta, ensure_ascii=False, indent=2), encoding="utf-8")
    return meta
