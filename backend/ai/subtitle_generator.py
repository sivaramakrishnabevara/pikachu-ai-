"""
PIKACHU AI — Automatic Telugu Subtitle Generator (Section 12)
Exports SRT & ASS with Telugu Unicode support, safe margins for 1080x1920 Shorts/Reels,
outline & shadow, and readable colors.
"""
from __future__ import annotations

import json
from pathlib import Path
from typing import Any

from app.config import STORAGE_DIR


def _fmt_srt_time(seconds: float) -> str:
    ms = int(round((seconds % 1) * 1000))
    total_s = int(seconds)
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    return f"{h:02d}:{m:02d}:{s:02d},{ms:03d}"


def _fmt_ass_time(seconds: float) -> str:
    cs = int(round((seconds % 1) * 100))
    total_s = int(seconds)
    h = total_s // 3600
    m = (total_s % 3600) // 60
    s = total_s % 60
    return f"{h:d}:{m:02d}:{s:02d}.{cs:02d}"


def generate_subtitles(
    story_id: str,
    scenes: list[dict[str, Any]],
    font_name: str = "Nirmala UI",
    font_size: int = 48,
) -> dict[str, Any]:
    sub_dir = STORAGE_DIR / "subtitles"
    sub_dir.mkdir(parents=True, exist_ok=True)

    srt_lines: list[str] = []
    ass_events: list[str] = []
    cues: list[dict[str, Any]] = []

    for idx, sc in enumerate(scenes, start=1):
        start = float(sc["start_time"])
        end = float(sc["end_time"])
        text = sc.get("subtitle_text") or sc.get("narration_telugu", "")
        cues.append({"index": idx, "start": start, "end": end, "text": text})

        srt_lines.append(f"{idx}\n{_fmt_srt_time(start)} --> {_fmt_srt_time(end)}\n{text}\n")
        ass_events.append(
            f"Dialogue: 0,{_fmt_ass_time(start)},{_fmt_ass_time(end)},Default,,0,0,0,,{text}"
        )

    srt_path = sub_dir / f"{story_id}.srt"
    srt_path.write_text("\n".join(srt_lines), encoding="utf-8")

    # ASS header with 1080x1920 PlayRes and safe bottom margin (MarginV=240 avoids Shorts/Reels UI)
    ass_header = f"""[Script Info]
Title: PIKACHU AI Telugu Subtitles
ScriptType: v4.00+
PlayResX: 1080
PlayResY: 1920
WrapStyle: 0
ScaledBorderAndShadow: yes

[V4+ Styles]
Format: Name, Fontname, Fontsize, PrimaryColour, SecondaryColour, OutlineColour, BackColour, Bold, Italic, Underline, StrikeOut, ScaleX, ScaleY, Spacing, Angle, BorderStyle, Outline, Shadow, Alignment, MarginL, MarginR, MarginV, Encoding
Style: Default,{font_name},{font_size},&H00FFFFFF,&H0000FFFF,&H001A1F33,&H80000000,-1,0,0,0,100,100,0,0,1,4,2,2,70,70,250,1

[Events]
Format: Layer, Start, End, Style, Name, MarginL, MarginR, MarginV, Effect, Text
"""
    ass_path = sub_dir / f"{story_id}.ass"
    ass_path.write_text(ass_header + "\n".join(ass_events) + "\n", encoding="utf-8")

    cues_path = sub_dir / f"{story_id}_cues.json"
    cues_path.write_text(json.dumps(cues, ensure_ascii=False, indent=2), encoding="utf-8")

    return {
        "story_id": story_id,
        "srt_path": str(srt_path),
        "ass_path": str(ass_path),
        "font_name": font_name,
        "font_size": font_size,
        "cues": cues,
    }
