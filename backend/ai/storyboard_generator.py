"""
PIKACHU AI — AI Storyboard Generator (Section 9)
Builds the 7-scene 45-second storyboard timeline:
  Scene 1: 0-3s   Opening
  Scene 2: 3-9s   Character introduction
  Scene 3: 9-16s  Story situation
  Scene 4: 16-24s Main event
  Scene 5: 24-32s Problem solving
  Scene 6: 32-40s Happy resolution
  Scene 7: 40-45s Moral or educational ending
"""
from __future__ import annotations

import json
import uuid
from pathlib import Path
from typing import Any

from app.config import STORAGE_DIR
from app.schemas.studio import StoryJSONSchema

DEFAULT_TIMELINE: list[tuple[int, float, float, str]] = [
    (1, 0.0, 3.0, "Interesting opening"),
    (2, 3.0, 9.0, "Character introduction"),
    (3, 9.0, 16.0, "Story situation"),
    (4, 16.0, 24.0, "Main event"),
    (5, 24.0, 32.0, "Problem solving"),
    (6, 32.0, 40.0, "Happy resolution"),
    (7, 40.0, 45.0, "Moral or educational ending"),
]


def build_storyboard(story: StoryJSONSchema) -> dict[str, Any]:
    storyboard_uuid = str(uuid.uuid4())
    scenes_out: list[dict[str, Any]] = []

    for idx, scene in enumerate(story.scenes):
        if idx < len(DEFAULT_TIMELINE):
            _, def_start, def_end, phase = DEFAULT_TIMELINE[idx]
        else:
            def_start, def_end, phase = scene.start_time, scene.end_time, "Story beat"

        scenes_out.append({
            "scene_number": scene.scene_number,
            "phase": phase,
            "start_time": scene.start_time if scene.start_time is not None else def_start,
            "end_time": scene.end_time if scene.end_time is not None else def_end,
            "duration": round((scene.end_time or def_end) - (scene.start_time or def_start), 2),
            "narration_telugu": scene.narration_telugu,
            "subtitle_text": scene.subtitle_text,
            "character_names": scene.character_names,
            "background_description": scene.background_description,
            "background_style": scene.background_style,
            "character_actions": scene.character_actions,
            "facial_expressions": scene.facial_expressions,
            "camera_movement": scene.camera_movement,
            "sound_effects": scene.sound_effects,
            "animation_instructions": scene.animation_instructions,
        })

    sb = {
        "storyboard_uuid": storyboard_uuid,
        "story_id": story.story_id,
        "title_telugu": story.title_telugu,
        "title_english": story.title_english,
        "total_duration_seconds": 45,
        "scene_count": len(scenes_out),
        "status": "ready",
        "scenes": scenes_out,
    }

    sb_path = STORAGE_DIR / "storyboards" / f"{storyboard_uuid}.json"
    sb_path.parent.mkdir(parents=True, exist_ok=True)
    sb_path.write_text(json.dumps(sb, ensure_ascii=False, indent=2), encoding="utf-8")
    sb["file_path"] = str(sb_path)
    return sb
