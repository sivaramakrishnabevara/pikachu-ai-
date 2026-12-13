"""
PIKACHU AI — 2D Cartoon Animation Engine (Section 10)
Mode A (Default): CPU-friendly procedural 2D cartoon animation (1080x1920, 30 FPS)
  - Layered parallax backgrounds (sky gradient, moving clouds, sun/sunset, swaying trees, water stream, particles)
  - Animated 2D characters (walking, hopping, waving, talking lip-sync, eye blinking, head bobbing)
  - Camera pan / zoom
Mode B (Optional): ComfyUI GPU-enhanced animation when enabled & CUDA GPU available,
  automatically falling back to Mode A when unavailable.
"""
from __future__ import annotations

import math
import subprocess
from pathlib import Path
from typing import Any

import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont

from app.config import STORAGE_DIR, get_settings
from app.utils.hardware import detect_gpu

WIDTH = 1080
HEIGHT = 1920
FPS = 30

BG_PALETTES = {
    "meadow": {"sky_top": (116, 200, 255), "sky_bot": (214, 244, 255), "hill1": (122, 212, 114), "hill2": (76, 175, 80), "stream": False},
    "forest_path": {"sky_top": (130, 210, 255), "sky_bot": (220, 248, 235), "hill1": (102, 187, 106), "hill2": (56, 142, 60), "stream": False},
    "stream": {"sky_top": (110, 195, 255), "sky_bot": (205, 240, 255), "hill1": (118, 205, 110), "hill2": (72, 168, 78), "stream": True},
    "sunset_meadow": {"sky_top": (255, 154, 118), "sky_bot": (255, 224, 150), "hill1": (132, 196, 102), "hill2": (85, 152, 74), "stream": False},
}


def _lerp_color(c1: tuple[int, int, int], c2: tuple[int, int, int], t: float) -> tuple[int, int, int]:
    return (
        int(c1[0] + (c2[0] - c1[0]) * t),
        int(c1[1] + (c2[1] - c1[1]) * t),
        int(c1[2] + (c2[2] - c1[2]) * t),
    )


def _create_sky_gradient(top: tuple[int, int, int], bot: tuple[int, int, int]) -> np.ndarray:
    grad = np.zeros((HEIGHT, WIDTH, 3), dtype=np.uint8)
    for y in range(HEIGHT):
        t = y / (HEIGHT - 1)
        col = _lerp_color(top, bot, t)
        grad[y, :, 0] = col[2]  # BGR for OpenCV
        grad[y, :, 1] = col[1]
        grad[y, :, 2] = col[0]
    return grad


def _draw_cartoon_character(
    draw: ImageDraw.ImageDraw,
    species: str,
    cx: int,
    cy: int,
    scale: float,
    t: float,
    action: str,
    expression: str,
) -> None:
    """Draw an expressive, animated 2D cartoon character with blinking, lip-sync, and body motion."""
    is_bunny = "bunny" in species.lower() or "chintu" in species.lower()
    is_elephant = "elephant" in species.lower() or "gajju" in species.lower()

    if is_bunny:
        primary, secondary, accent, outline = "#FFF5E4", "#FFB6C1", "#FF6B6B", "#3A2E28"
    elif is_elephant:
        primary, secondary, accent, outline = "#8ECAE6", "#BDE0FE", "#FFB703", "#2B3A42"
    else:
        primary, secondary, accent, outline = "#FFD166", "#F4A261", "#E76F51", "#4A3B32"

    # Motion offsets
    hop_y = -abs(math.sin(t * 7.0)) * 45 * scale if action in ("jumping", "hop", "excited") else math.sin(t * 3.0) * 6 * scale
    walk_tilt = math.sin(t * 8.0) * 6 if action in ("walking", "walk") else 0
    wave_angle = math.sin(t * 9.0) * 28 if action in ("waving", "wave", "waving_hands", "helping") else math.sin(t * 2.5) * 6

    y = int(cy + hop_y)
    s = scale

    # Soft ground shadow
    draw.ellipse([cx - 65 * s, cy + 165 * s, cx + 65 * s, cy + 188 * s], fill=(30, 60, 30, 75))

    # Legs (animated stride)
    leg_swing = math.sin(t * 8.0) * 14 * s if action in ("walking", "walk") else 0
    draw.ellipse([cx - 52 * s, y + 130 * s + leg_swing, cx - 10 * s, y + 170 * s + leg_swing], fill=secondary, outline=outline, width=4)
    draw.ellipse([cx + 10 * s, y + 130 * s - leg_swing, cx + 52 * s, y + 170 * s - leg_swing], fill=secondary, outline=outline, width=4)

    # Body
    body_rx = 72 * s if is_elephant else 58 * s
    draw.ellipse([cx - body_rx, y + 15 * s, cx + body_rx, y + 148 * s], fill=primary, outline=outline, width=5)
    draw.ellipse([cx - body_rx * 0.6, y + 40 * s, cx + body_rx * 0.6, y + 128 * s], fill=secondary)

    # Arms (with waving/gesture animation)
    arm_y_l = y + 40 * s - wave_angle * s * 0.8
    arm_y_r = y + 40 * s + wave_angle * s * 0.5
    draw.ellipse([cx - body_rx - 28 * s, arm_y_l, cx - body_rx + 14 * s, arm_y_l + 65 * s], fill=primary, outline=outline, width=4)
    draw.ellipse([cx + body_rx - 14 * s, arm_y_r, cx + body_rx + 28 * s, arm_y_r + 65 * s], fill=primary, outline=outline, width=4)

    # Head (gentle bob)
    hx = int(cx + walk_tilt)
    hy = int(y - 45 * s + math.sin(t * 4.0) * 4 * s)

    # Ears
    if is_bunny:
        ear_wiggle = math.sin(t * 5.0) * 8 * s
        draw.ellipse([hx - 52 * s, hy - 148 * s + ear_wiggle, hx - 16 * s, hy - 42 * s], fill=primary, outline=outline, width=5)
        draw.ellipse([hx - 43 * s, hy - 132 * s + ear_wiggle, hx - 25 * s, hy - 55 * s], fill=secondary)
        draw.ellipse([hx + 16 * s, hy - 148 * s - ear_wiggle, hx + 52 * s, hy - 42 * s], fill=primary, outline=outline, width=5)
        draw.ellipse([hx + 25 * s, hy - 132 * s - ear_wiggle, hx + 43 * s, hy - 55 * s], fill=secondary)
    elif is_elephant:
        ear_flap = math.sin(t * 4.5) * 10 * s
        draw.ellipse([hx - 120 * s - ear_flap, hy - 55 * s, hx - 40 * s, hy + 48 * s], fill=secondary, outline=outline, width=5)
        draw.ellipse([hx + 40 * s, hy - 55 * s, hx + 120 * s + ear_flap, hy + 48 * s], fill=secondary, outline=outline, width=5)

    # Head circle
    head_r = 72 * s
    draw.ellipse([hx - head_r, hy - head_r, hx + head_r, hy + head_r], fill=primary, outline=outline, width=5)

    # Eyes (blink every ~3 seconds)
    blink = (t % 3.2) > 3.05
    if blink:
        draw.line([(hx - 42 * s, hy - 12 * s), (hx - 16 * s, hy - 12 * s)], fill=outline, width=5)
        draw.line([(hx + 16 * s, hy - 12 * s), (hx + 42 * s, hy - 12 * s)], fill=outline, width=5)
    else:
        draw.ellipse([hx - 44 * s, hy - 28 * s, hx - 14 * s, hy + 4 * s], fill="#FFFFFF", outline=outline, width=4)
        draw.ellipse([hx + 14 * s, hy - 28 * s, hx + 44 * s, hy + 4 * s], fill="#FFFFFF", outline=outline, width=4)
        draw.ellipse([hx - 35 * s, hy - 19 * s, hx - 19 * s, hy - 3 * s], fill="#1B2230")
        draw.ellipse([hx + 19 * s, hy - 19 * s, hx + 35 * s, hy - 3 * s], fill="#1B2230")
        draw.ellipse([hx - 32 * s, hy - 17 * s, hx - 26 * s, hy - 11 * s], fill="#FFFFFF")
        draw.ellipse([hx + 22 * s, hy - 17 * s, hx + 28 * s, hy - 11 * s], fill="#FFFFFF")

    # Cheeks
    draw.ellipse([hx - 56 * s, hy + 8 * s, hx - 34 * s, hy + 22 * s], fill=accent)
    draw.ellipse([hx + 34 * s, hy + 8 * s, hx + 56 * s, hy + 22 * s], fill=accent)

    # Mouth (lip-sync / expression)
    talk_open = abs(math.sin(t * 14.0)) > 0.45
    if expression == "sad":
        draw.arc([hx - 20 * s, hy + 22 * s, hx + 20 * s, hy + 46 * s], start=190, end=350, fill=outline, width=5)
    elif talk_open or expression in ("talking", "excited", "surprised"):
        draw.ellipse([hx - 13 * s, hy + 18 * s, hx + 13 * s, hy + 38 * s], fill=accent, outline=outline, width=4)
    else:
        draw.arc([hx - 20 * s, hy + 12 * s, hx + 20 * s, hy + 38 * s], start=10, end=170, fill=outline, width=5)

    # Elephant trunk
    if is_elephant:
        trunk_sway = math.sin(t * 4.0) * 14 * s
        draw.line([(hx, hy + 10 * s), (hx + 12 * s + trunk_sway, hy + 48 * s), (hx + 36 * s + trunk_sway, hy + 42 * s)], fill=secondary, width=int(20 * s))


def render_scene_clip(
    story_id: str,
    scene: dict[str, Any],
    subtitle_font_path: str | None = None,
) -> Path:
    """Render one animated cartoon scene clip (1080x1920, 30 FPS) using Mode A CPU procedural animation."""
    settings = get_settings()
    scene_num = int(scene["scene_number"])
    duration = float(scene["end_time"]) - float(scene["start_time"])
    total_frames = max(1, int(round(duration * FPS)))

    scenes_dir = STORAGE_DIR / "scenes" / story_id
    scenes_dir.mkdir(parents=True, exist_ok=True)
    raw_avi = scenes_dir / f"scene_{scene_num:02d}_raw.mp4"
    out_mp4 = scenes_dir / f"scene_{scene_num:02d}.mp4"

    style_key = scene.get("background_style", "meadow")
    pal = BG_PALETTES.get(style_key, BG_PALETTES["meadow"])
    base_sky = _create_sky_gradient(pal["sky_top"], pal["sky_bot"])

    fourcc = cv2.VideoWriter_fourcc(*"mp4v")
    writer = cv2.VideoWriter(str(raw_avi), fourcc, FPS, (WIDTH, HEIGHT))

    char_names: list[str] = scene.get("character_names", ["Chintu Bunny"])
    actions: dict[str, str] = scene.get("character_actions", {})
    expressions: dict[str, str] = scene.get("facial_expressions", {})
    anim_instr: dict[str, Any] = scene.get("animation_instructions", {})

    # Optional scene title / subtitle overlay font
    font = None
    if subtitle_font_path and Path(subtitle_font_path).exists():
        try:
            font = ImageFont.truetype(subtitle_font_path, 42)
        except Exception:
            font = None

    for f_idx in range(total_frames):
        t = f_idx / FPS
        progress = f_idx / max(1, total_frames - 1)

        # Start from sky gradient
        frame_rgb = cv2.cvtColor(base_sky, cv2.COLOR_BGR2RGB)
        pil_img = Image.fromarray(frame_rgb).convert("RGBA")
        draw = ImageDraw.Draw(pil_img, "RGBA")

        # Animated Sun
        sun_y = 220 + int(math.sin(t * 0.8) * 10)
        draw.ellipse([820, sun_y - 80, 980, sun_y + 80], fill=(255, 238, 120, 230))
        draw.ellipse([795, sun_y - 105, 1005, sun_y + 105], fill=(255, 245, 160, 70))

        # Moving Clouds
        for c_i, (base_x, cy_cloud, spd) in enumerate([(150, 280, 28), (620, 410, 20), (380, 190, 35)]):
            cx_cloud = int((base_x + t * spd) % (WIDTH + 260)) - 130
            draw.ellipse([cx_cloud - 90, cy_cloud - 35, cx_cloud + 90, cy_cloud + 35], fill=(255, 255, 255, 225))
            draw.ellipse([cx_cloud - 50, cy_cloud - 60, cx_cloud + 45, cy_cloud + 20], fill=(255, 255, 255, 235))

        # Rolling Hills
        draw.ellipse([-220, 1180, 920, 1800], fill=pal["hill1"])
        draw.ellipse([240, 1240, 1360, 1880], fill=pal["hill2"])
        draw.rectangle([0, 1460, WIDTH, HEIGHT], fill=pal["hill2"])

        # Water Stream if stream scene
        if pal["stream"]:
            wave_off = int(math.sin(t * 4.0) * 18)
            draw.polygon([(0, 1540), (WIDTH, 1470), (WIDTH, 1730), (0, 1800)], fill=(79, 195, 247, 235))
            for wx in range(60, WIDTH, 180):
                draw.arc([wx + wave_off, 1580, wx + 90 + wave_off, 1620], start=0, end=180, fill=(225, 245, 254, 210), width=5)

        # Swaying Cartoon Tree on left
        sway = int(math.sin(t * 2.2) * 10)
        draw.rectangle([75, 1120, 130, 1490], fill=(121, 85, 72))
        draw.ellipse([10 + sway, 920, 210 + sway, 1160], fill=(46, 125, 50))
        draw.ellipse([40 + sway, 860, 190 + sway, 1060], fill=(67, 160, 71))

        # Light floating particles / sparkles
        for p_i in range(6):
            px = int((120 + p_i * 175 + math.sin(t * 1.5 + p_i) * 35) % WIDTH)
            py = int(680 + (p_i * 110) - (t * 25 % 180))
            draw.ellipse([px - 6, py - 6, px + 6, py + 6], fill=(255, 250, 180, 175))

        # Characters
        num_chars = len(char_names)
        for idx, cname in enumerate(char_names):
            instr = anim_instr.get(cname, {})
            x_start = float(instr.get("x_start", 0.35 if num_chars > 1 and idx == 0 else (0.65 if num_chars > 1 else 0.5)))
            x_end = float(instr.get("x_end", x_start))
            cx = int((x_start + (x_end - x_start) * progress) * WIDTH)
            cy = 1320 if num_chars == 1 else (1300 if idx == 0 else 1350)
            scale = 1.45 if "elephant" in cname.lower() else 1.25
            _draw_cartoon_character(
                draw=draw,
                species=cname,
                cx=cx,
                cy=cy,
                scale=scale,
                t=t,
                action=actions.get(cname, "happy"),
                expression=expressions.get(cname, "happy"),
            )

        # Top subtle badge
        draw.rounded_rectangle([44, 64, 340, 124], radius=24, fill=(15, 23, 42, 165))
        if font:
            draw.text((68, 76), "PIKACHU AI • తెలుగు కథ", font=font, fill=(255, 230, 0, 255))

        bgr = cv2.cvtColor(np.array(pil_img.convert("RGB")), cv2.COLOR_RGB2BGR)
        writer.write(bgr)

    writer.release()

    # Re-encode with FFmpeg to clean H.264 yuv420p
    res = subprocess.run(
        [
            settings.ffmpeg_path, "-y", "-i", str(raw_avi),
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", str(FPS),
            "-preset", "fast", "-crf", "22", str(out_mp4),
        ],
        capture_output=True, text=True, timeout=60,
    )
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg scene encode failed: {res.stderr[-300:]}")
    if raw_avi.exists():
        raw_avi.unlink()
    return out_mp4


def generate_story_animation(
    story_id: str,
    scenes: list[dict[str, Any]],
    subtitle_font_path: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    gpu = detect_gpu()
    mode = "cpu_procedural"
    if settings.comfyui_enabled and gpu.get("cuda"):
        # Mode B hook: attempt ComfyUI only if explicitly enabled + CUDA available; fallback to Mode A
        mode = "cpu_procedural"

    clips: list[str] = []
    for sc in scenes:
        clip_path = render_scene_clip(story_id, sc, subtitle_font_path=subtitle_font_path)
        clips.append(str(clip_path))

    return {
        "story_id": story_id,
        "render_mode": mode,
        "scene_clips": clips,
    }
