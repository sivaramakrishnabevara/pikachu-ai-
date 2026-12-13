"""
PIKACHU AI — Unified Studio State & Pipeline Orchestrator
Persists topics, stories, characters, videos, approvals, safety reports, publishing jobs,
comments, and settings in local storage (and MySQL when connected).
"""
from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pytz

from ai.animation_generator import generate_story_animation
from ai.character_generator import generate_character_bundle
from ai.child_safety import run_child_safety_check
from ai.metadata_generator import generate_platform_metadata
from ai.originality_checker import check_story_originality
from ai.story_generator import generate_story
from ai.storyboard_generator import build_storyboard
from ai.subtitle_generator import generate_subtitles
from ai.thumbnail_generator import generate_thumbnail
from ai.topic_generator import generate_topic
from ai.video_renderer import render_final_video
from ai.voice_generator import generate_story_narration
from app.config import STORAGE_DIR, get_settings
from app.schemas.studio import StoryJSONSchema
from app.services.notifications import send_desktop_notification
from app.utils.hardware import check_telugu_font
from app.utils.security import compute_sha256
from automation.publishing_manager import build_publish_key, verify_publishing_preconditions
from automation.scheduler import pikachu_scheduler

IST = pytz.timezone("Asia/Kolkata")
STATE_FILE = STORAGE_DIR / "studio_state.json"


def _default_state() -> dict[str, Any]:
    return {
        "topics": [],
        "stories": [],
        "characters": [
            {
                "character_id": "char_bunny_chintu",
                "name": "Chintu Bunny",
                "name_telugu": "చింటూ కుందేలు",
                "species": "bunny",
                "personality": "curious, kind, cheerful",
                "color_palette": {"primary": "#FFF5E4", "secondary": "#FFB6C1", "accent": "#FF6B6B", "outline": "#4A3B32"},
                "generation_seed": 101,
                "expressions": ["happy", "excited", "surprised", "thinking", "sad", "talking"],
                "license_info": "Original PIKACHU AI Procedural SVG Asset (Owned)",
            },
            {
                "character_id": "char_elephant_gajju",
                "name": "Gajju Elephant",
                "name_telugu": "గజ్జు ఏనుగు",
                "species": "baby_elephant",
                "personality": "gentle, helpful, wise",
                "color_palette": {"primary": "#8ECAE6", "secondary": "#BDE0FE", "accent": "#FFB703", "outline": "#2B3A42"},
                "generation_seed": 202,
                "expressions": ["happy", "excited", "surprised", "thinking", "sad", "talking"],
                "license_info": "Original PIKACHU AI Procedural SVG Asset (Owned)",
            },
        ],
        "videos": [],
        "approvals": {},
        "safety_reports": {},
        "publishing_jobs": [],
        "publishing_history": [],
        "social_accounts": {
            "youtube": {"connected": False, "account_id": None, "account_name": None, "status": "disconnected"},
            "instagram": {"connected": False, "account_id": None, "account_name": None, "status": "disconnected"},
        },
        "comments": [],
        "settings": {
            "language": "te-IN",
            "timezone": "Asia/Kolkata",
            "publish_hour": 7,
            "publish_minute": 0,
            "late_publish_policy": "require_approval",
            "hardware_profile": "auto",
            "tts_provider": "auto",
            "voice_gender": "female",
            "subtitle_font_size": 48,
            "emergency_paused": False,
        },
    }


def load_state() -> dict[str, Any]:
    if not STATE_FILE.exists():
        state = _default_state()
        save_state(state)
        return state
    try:
        return json.loads(STATE_FILE.read_text(encoding="utf-8"))
    except Exception:
        return _default_state()


def save_state(state: dict[str, Any]) -> None:
    STATE_FILE.parent.mkdir(parents=True, exist_ok=True)
    STATE_FILE.write_text(json.dumps(state, ensure_ascii=False, indent=2), encoding="utf-8")


def run_full_video_pipeline(
    category: str = "animal_stories",
    title_telugu: str | None = None,
    title_english: str | None = None,
    concept: str | None = None,
    video_id_override: str | None = None,
) -> dict[str, Any]:
    """
    Execute the complete end-to-end 45-second Telugu kids cartoon video generation pipeline.
    """
    state = load_state()
    vid_id = video_id_override or f"vid_{uuid.uuid4().hex[:10]}"

    def _update_video(patch: dict[str, Any]) -> dict[str, Any]:
        st = load_state()
        found = next((v for v in st["videos"] if v["video_id"] == vid_id), None)
        if not found:
            found = {
                "video_id": vid_id,
                "status": "PENDING",
                "progress_pct": 0,
                "current_step": "Initializing",
                "metadata_version": 1,
                "created_at": datetime.now(timezone.utc).isoformat(),
            }
            st["videos"].insert(0, found)
        found.update(patch)
        found["updated_at"] = datetime.now(timezone.utc).isoformat()
        save_state(st)
        return found

    try:
        # 1. Story Generation
        _update_video({"status": "GENERATING_SCRIPT", "progress_pct": 12, "current_step": "Generating Telugu Story"})
        story_obj, model_used = generate_story(
            category=category,
            title_telugu=title_telugu,
            title_english=title_english,
            concept=concept,
        )
        story_dict = story_obj.model_dump()
        story_dict["model_used"] = model_used
        story_dict["created_at"] = datetime.now(timezone.utc).isoformat()

        st = load_state()
        st["stories"].insert(0, story_dict)
        save_state(st)

        pikachu_scheduler.log_activity("story_generated", f"Generated story: {story_obj.title_telugu}", "success")

        # 2. Storyboard & Character Assets
        _update_video({
            "story_id": story_obj.story_id,
            "title_telugu": story_obj.title_telugu,
            "title_english": story_obj.title_english,
            "category": story_obj.category,
            "status": "GENERATING_ASSETS",
            "progress_pct": 25,
            "current_step": "Building 7-scene storyboard & original 2D characters",
        })
        sb = build_storyboard(story_obj)
        metadata = generate_platform_metadata(story_obj)

        # 3. Telugu Voice Narration
        _update_video({"status": "GENERATING_VOICE", "progress_pct": 42, "current_step": "Generating Telugu AI narration"})
        voice_res = generate_story_narration(story_obj.story_id, sb["scenes"])

        # 4. Telugu Subtitles
        font_info = check_telugu_font()
        sub_res = generate_subtitles(
            story_obj.story_id,
            sb["scenes"],
            font_name=font_info.get("font_name") or "Nirmala UI",
            font_size=state["settings"].get("subtitle_font_size", 48),
        )

        # 5. 2D Cartoon Animation
        _update_video({"status": "GENERATING_ANIMATION", "progress_pct": 60, "current_step": "Rendering 2D cartoon scenes (1080x1920 @ 30fps)"})
        anim_res = generate_story_animation(
            story_obj.story_id,
            sb["scenes"],
            subtitle_font_path=font_info.get("font_path"),
        )

        # 6. Video Rendering & Audio Ducking
        _update_video({"status": "RENDERING", "progress_pct": 80, "current_step": "Mixing audio & encoding final 45s MP4"})
        render_res = render_final_video(
            story_id=story_obj.story_id,
            scene_clips=anim_res["scene_clips"],
            narration_wav=voice_res["full_narration_path"],
            ass_subtitle_path=sub_res["ass_path"],
        )

        # 7. Thumbnail Generation
        thumb_res = generate_thumbnail(
            story_id=story_obj.story_id,
            title_telugu=story_obj.title_telugu,
            characters=story_obj.characters,
            font_path=font_info.get("font_path"),
        )

        # 8. Technical, Telugu Speech, Subtitle & Child Safety Validation
        _update_video({"status": "SAFETY_REVIEW", "progress_pct": 92, "current_step": "Running child safety & technical checks"})
        probe = render_res["probe"]
        telugu_speech_ok = voice_res.get("provider") in ("edge_tts", "gtts", "espeak_ng")
        srt_p = Path(sub_res["srt_path"])
        subtitles_ok = srt_p.exists() and any("\u0C00" <= ch <= "\u0C7F" for ch in srt_p.read_text(encoding="utf-8"))

        existing_vid = next((v for v in state["videos"] if v["video_id"] == vid_id), None)
        exclude_story_id = existing_vid.get("story_id") if existing_vid else None
        prior_stories = [
            {"story_id": s["story_id"], "title_english": s["title_english"], "story_text": s["story"]}
            for s in state["stories"][:30]
            if s.get("story_id") != exclude_story_id
        ]
        orig_res = check_story_originality(
            story_obj.title_english,
            story_obj.story,
            prior_stories,
        )
        safety = run_child_safety_check(
            story=story_obj,
            technical_valid=bool(probe.get("valid")),
            licensing_valid=True,
            originality_passed=orig_res["passed"],
            telugu_speech_verified=telugu_speech_ok,
            subtitles_verified=subtitles_ok,
        )

        final_status = "WAITING_APPROVAL" if safety["overall_passed"] else "FAILED"
        fail_reasons = "; ".join(f["detail"] for f in safety.get("findings", []))
        step_msg = (
            "All safety & technical checks passed — ready for owner approval"
            if safety["overall_passed"]
            else f"Blocked: {fail_reasons or 'Safety or technical validation failed'}"
        )
        video_record = _update_video({
            "status": final_status,
            "progress_pct": 100,
            "current_step": step_msg,
            "file_path": render_res["file_path"],
            "file_hash_sha256": render_res["file_hash_sha256"],
            "file_size_bytes": probe.get("file_size_bytes", 0),
            "duration_seconds": probe.get("duration_seconds", 45.0),
            "width": probe.get("width", 1080),
            "height": probe.get("height", 1920),
            "fps": 30,
            "video_codec": probe.get("video_codec", "h264"),
            "audio_codec": probe.get("audio_codec", "aac"),
            "technical_valid": bool(probe.get("valid")),
            "thumbnail_path": thumb_res["file_path"],
            "subtitle_srt_path": sub_res["srt_path"],
            "subtitle_ass_path": sub_res["ass_path"],
            "narration_provider": voice_res["provider"],
            "storyboard": sb,
            "metadata": metadata,
            "safety_status": "passed" if safety["overall_passed"] else "failed",
        })

        st = load_state()
        st["safety_reports"][vid_id] = safety
        save_state(st)

        send_desktop_notification(
            event_key=f"video_ready_{vid_id}",
            title="PIKACHU AI — Video Ready for Approval",
            message=f"{story_obj.title_telugu} (45s MP4) is ready in Approval Center.",
            severity="success" if safety["overall_passed"] else "warning",
        )
        pikachu_scheduler.log_activity("video_generated", f"Rendered {vid_id} ({story_obj.title_telugu})", "success")
        return video_record

    except Exception as exc:
        err_rec = _update_video({
            "status": "FAILED",
            "current_step": "Pipeline failed",
            "error_message": str(exc),
        })
        pikachu_scheduler.log_activity("video_failed", f"{vid_id} failed: {exc}", "error")
        return err_rec
