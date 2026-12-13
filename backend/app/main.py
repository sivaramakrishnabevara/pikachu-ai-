"""
PIKACHU AI — FastAPI Backend Application (Section 28)
Bound to localhost (127.0.0.1) by default.
"""
from __future__ import annotations

import asyncio
import json
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

import pytz
from fastapi import BackgroundTasks, Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, StreamingResponse

from ai.character_generator import generate_character_bundle
from ai.child_safety import run_child_safety_check
from ai.story_generator import generate_story
from ai.storyboard_generator import build_storyboard
from ai.subtitle_generator import generate_subtitles
from ai.topic_generator import generate_topic
from ai.video_renderer import probe_video_file
from ai.voice_generator import generate_story_narration
from app.config import STORAGE_DIR, get_settings
from app.database import check_mysql_health
from app.services.mysql_sync import sync_youtube_upload_to_mysql
from app.schemas.studio import (
    CharacterGenerateRequest,
    PublishScheduleRequest,
    StoryGenerateRequest,
    StoryJSONSchema,
    TopicGenerateRequest,
    VideoApproveRequest,
    VideoRejectRequest,
)
from app.services.notifications import get_notifications, send_desktop_notification
from app.services.studio_store import load_state, run_full_video_pipeline, save_state
from app.utils.hardware import detect_hardware_and_environment
from app.utils.security import compute_sha256, safe_resolve_path, verify_local_api_token
from automation.publishing_manager import build_publish_key, verify_publishing_preconditions
from automation.scheduler import pikachu_scheduler
from integrations.oauth_manager import delete_platform_tokens
from integrations.youtube_analytics import fetch_youtube_channel_analytics, fetch_youtube_channel_overview
from integrations.youtube_api import (
    build_youtube_auth_url,
    exchange_youtube_code,
    get_youtube_project_restrictions_info,
    update_youtube_video_visibility,
    upload_youtube_short,
    verify_youtube_video_status,
)
from pydantic import BaseModel
from typing import Literal

IST = pytz.timezone("Asia/Kolkata")
settings = get_settings()

@asynccontextmanager
async def lifespan(_app: FastAPI):
    if settings.auto_start_scheduler or settings.app_env == "production":
        pikachu_scheduler.start()
    yield
    if pikachu_scheduler.running:
        pikachu_scheduler.pause()


app = FastAPI(
    title="PIKACHU AI — YouTube Shorts Automation Studio",
    version="1.0.0",
    docs_url="/api/docs",
    openapi_url="/api/openapi.json",
    lifespan=lifespan,
)

_allowed_origins = [o.strip() for o in settings.cors_origins.split(",") if o.strip()]
if settings.frontend_url and settings.frontend_url not in _allowed_origins:
    _allowed_origins.append(settings.frontend_url)

app.add_middleware(
    CORSMiddleware,
    allow_origins=_allowed_origins,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.get("/api/health")
def health_check() -> dict[str, Any]:
    return {
        "status": "ok",
        "app": settings.app_name,
        "timezone": settings.timezone,
        "timestamp_utc": datetime.now(timezone.utc).isoformat(),
        "timestamp_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
    }


@app.get("/api/system/status")
def system_status() -> dict[str, Any]:
    return {
        "backend": "running",
        "mysql": check_mysql_health(),
        "scheduler": pikachu_scheduler.status(),
        "notifications_unread": sum(1 for n in get_notifications() if not n["is_read"]),
    }


@app.get("/api/system/hardware")
def system_hardware() -> dict[str, Any]:
    return detect_hardware_and_environment()


@app.get("/api/dashboard")
def get_dashboard(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    hw = detect_hardware_and_environment()
    videos = state.get("videos", [])
    pending_approvals = [v for v in videos if v.get("status") == "WAITING_APPROVAL"]
    published = [v for v in videos if v.get("status") == "PUBLISHED"]
    scheduled = [v for v in videos if v.get("status") == "SCHEDULED"]
    yt_acc = state.get("social_accounts", {}).get("youtube", {})
    yt_stats = yt_acc.get("statistics", {})

    latest_upload = next(iter(_YT_UPLOAD_PROGRESS.values()), None)
    if not latest_upload and videos:
        v0 = videos[0]
        if v0.get("youtube_video_id") or v0.get("youtube_private_test_id"):
            latest_upload = {
                "video_id": v0.get("video_id"),
                "uploading": False,
                "progress_pct": 100,
                "youtube_video_id": v0.get("youtube_video_id") or v0.get("youtube_private_test_id"),
                "privacy_status": v0.get("youtube_privacy_status"),
                "processing_status": v0.get("youtube_processing_status"),
                "status_message": f"YouTube ID {v0.get('youtube_video_id') or v0.get('youtube_private_test_id')}",
            }

    return {
        "welcome": "Welcome to PIKACHU AI — YouTube Shorts Studio",
        "assistant_status": "Paused" if pikachu_scheduler.paused else ("Active" if pikachu_scheduler.running else "Standby"),
        "ist_datetime": datetime.now(IST).strftime("%A, %d %b %Y • %I:%M:%S %p IST"),
        "next_publishing": pikachu_scheduler.next_7am_ist(),
        "todays_scheduled_video": scheduled[0] if scheduled else (pending_approvals[0] if pending_approvals else None),
        "latest_video_progress": videos[0] if videos else None,
        "latest_upload_progress": latest_upload,
        "youtube_account": yt_acc,
        "counts": {
            "total_subscribers": int(yt_stats.get("subscriberCount", 0)) if yt_stats else 0,
            "total_channel_views": int(yt_stats.get("viewCount", 0)) if yt_stats else 0,
            "total_videos": len(videos),
            "published_shorts": len(published),
            "pending_approvals": len(pending_approvals),
            "scheduled_shorts": len(scheduled),
        },
        "hardware": {
            "cpu_usage_pct": hw["cpu"]["usage_percent"],
            "ram_usage_pct": hw["ram"]["usage_percent"],
            "ram_total_gb": hw["ram"]["total_gb"],
            "gpu_available": hw["gpu"]["available"],
            "gpu_name": hw["gpu"]["name"],
            "disk_free_gb": hw["disk"]["free_gb"],
            "profile": hw["recommended_profile"],
        },
        "automation": pikachu_scheduler.status(),
        "recent_activities": pikachu_scheduler.activity_logs[:12],
    }


# --- Topics ---
@app.post("/api/topics/generate")
def api_generate_topic(req: TopicGenerateRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    existing = [t["title_english"] for t in state.get("topics", [])]
    topic = generate_topic(
        category_slug=req.category,
        weekday=req.weekday,
        existing_titles=existing,
        manual_title_telugu=req.manual_title_telugu,
        manual_title_english=req.manual_title_english,
        manual_concept=req.manual_concept,
    )
    topic["created_at"] = datetime.now(timezone.utc).isoformat()
    state["topics"].insert(0, topic)
    save_state(state)
    return topic


@app.get("/api/topics")
def api_list_topics() -> list[dict[str, Any]]:
    return load_state().get("topics", [])


# --- Stories ---
@app.post("/api/stories/generate")
def api_generate_story(req: StoryGenerateRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    story, model_used = generate_story(
        category=req.category,
        title_telugu=req.title_telugu,
        title_english=req.title_english,
        concept=req.concept,
        characters=req.characters,
    )
    story_dict = story.model_dump()
    story_dict["model_used"] = model_used
    story_dict["created_at"] = datetime.now(timezone.utc).isoformat()

    state = load_state()
    state["stories"].insert(0, story_dict)
    save_state(state)
    send_desktop_notification(f"story_{story.story_id}", "Story Generated", f"{story.title_telugu} is ready.", "info", False)
    return story_dict


@app.get("/api/stories")
def api_list_stories() -> list[dict[str, Any]]:
    return load_state().get("stories", [])


@app.put("/api/stories/{story_id}")
def api_update_story(story_id: str, payload: StoryJSONSchema, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    for idx, s in enumerate(state.get("stories", [])):
        if s["story_id"] == story_id:
            updated = payload.model_dump()
            updated["updated_at"] = datetime.now(timezone.utc).isoformat()
            state["stories"][idx] = updated
            save_state(state)
            return updated
    raise HTTPException(status_code=404, detail="Story not found")


# --- Characters ---
@app.post("/api/characters/generate")
def api_generate_character(req: CharacterGenerateRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    palette = {
        "primary": req.primary_color,
        "secondary": req.secondary_color,
        "accent": req.accent_color,
        "outline": "#3A2E28",
    }
    char_meta = generate_character_bundle(
        name=req.name,
        name_telugu=req.name_telugu,
        species=req.species,
        personality=req.personality,
        color_palette=palette,
        generation_seed=req.generation_seed,
    )
    state = load_state()
    state["characters"].insert(0, char_meta)
    save_state(state)
    return char_meta


@app.get("/api/characters")
def api_list_characters() -> list[dict[str, Any]]:
    return load_state().get("characters", [])


# --- Storyboard, Animation, Voice, Subtitles ---
@app.post("/api/storyboards/generate")
def api_generate_storyboard(story: StoryJSONSchema, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    return build_storyboard(story)


@app.post("/api/voice/generate")
def api_generate_voice(story: StoryJSONSchema, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    sb = build_storyboard(story)
    return generate_story_narration(story.story_id, sb["scenes"])


@app.post("/api/subtitles/generate")
def api_generate_subtitles(story: StoryJSONSchema, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    sb = build_storyboard(story)
    return generate_subtitles(story.story_id, sb["scenes"])


@app.post("/api/animations/generate")
def api_generate_animation(story: StoryJSONSchema, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    from ai.animation_generator import generate_story_animation
    sb = build_storyboard(story)
    return generate_story_animation(story.story_id, sb["scenes"])


# --- Videos & Full Pipeline ---
@app.post("/api/videos/generate")
def api_generate_video(
    background_tasks: BackgroundTasks,
    req: StoryGenerateRequest | None = None,
    sync: bool = Query(default=False),
    _actor: str = Depends(verify_local_api_token),
) -> dict[str, Any]:
    req = req or StoryGenerateRequest()
    vid_id = f"vid_{uuid.uuid4().hex[:10]}"
    if sync:
        return run_full_video_pipeline(
            category=req.category,
            title_telugu=req.title_telugu,
            title_english=req.title_english,
            concept=req.concept,
            video_id_override=vid_id,
        )

    state = load_state()
    stub = {
        "video_id": vid_id,
        "title_telugu": req.title_telugu or "చిన్న కుందేలు మరియు మంచి స్నేహితుడు",
        "title_english": req.title_english or "The Little Bunny and the Good Friend",
        "category": req.category,
        "status": "PENDING",
        "progress_pct": 5,
        "current_step": "Queued for generation",
        "metadata_version": 1,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    state["videos"].insert(0, stub)
    save_state(state)
    background_tasks.add_task(
        run_full_video_pipeline,
        category=req.category,
        title_telugu=req.title_telugu,
        title_english=req.title_english,
        concept=req.concept,
        video_id_override=vid_id,
    )
    return stub


@app.post("/api/videos/{video_id}/render")
def api_rerender_video(video_id: str, background_tasks: BackgroundTasks, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    background_tasks.add_task(
        run_full_video_pipeline,
        category=vid.get("category", "animal_stories"),
        title_telugu=vid.get("title_telugu"),
        title_english=vid.get("title_english"),
        video_id_override=video_id,
    )
    return {"video_id": video_id, "status": "RENDERING"}


@app.get("/api/videos")
def api_list_videos(status: str | None = None) -> list[dict[str, Any]]:
    videos = load_state().get("videos", [])
    if status:
        videos = [v for v in videos if v.get("status") == status]
    return videos


@app.get("/api/videos/{video_id}")
def api_get_video(video_id: str) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    return {
        **vid,
        "safety_report": state.get("safety_reports", {}).get(video_id),
        "approval": state.get("approvals", {}).get(video_id),
    }


@app.get("/api/videos/{video_id}/progress")
def api_video_progress(video_id: str) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    return {
        "video_id": video_id,
        "status": vid.get("status"),
        "progress_pct": vid.get("progress_pct", 0),
        "current_step": vid.get("current_step", ""),
        "error_message": vid.get("error_message"),
    }


@app.get("/api/videos/{video_id}/events")
async def api_video_events_sse(video_id: str):
    """Server-Sent Events endpoint for live video generation progress."""
    async def event_stream():
        for _ in range(90):
            state = load_state()
            vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
            if not vid:
                yield f"data: {json.dumps({'error': 'not_found'})}\n\n"
                break
            payload = {
                "video_id": video_id,
                "status": vid.get("status"),
                "progress_pct": vid.get("progress_pct", 0),
                "current_step": vid.get("current_step", ""),
            }
            yield f"data: {json.dumps(payload)}\n\n"
            if vid.get("status") in ("WAITING_APPROVAL", "APPROVED", "FAILED", "REJECTED", "PUBLISHED"):
                break
            await asyncio.sleep(1.0)

    return StreamingResponse(event_stream(), media_type="text/event-stream")


@app.get("/api/videos/{video_id}/preview")
def api_preview_video(video_id: str):
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid or not vid.get("file_path"):
        raise HTTPException(status_code=404, detail="Video file not available")
    path = safe_resolve_path(vid["file_path"], STORAGE_DIR)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Video file missing on disk")
    return FileResponse(path, media_type="video/mp4", filename=path.name)


@app.get("/api/videos/{video_id}/thumbnail")
def api_video_thumbnail(video_id: str):
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid or not vid.get("thumbnail_path"):
        raise HTTPException(status_code=404, detail="Thumbnail not available")
    path = safe_resolve_path(vid["thumbnail_path"], STORAGE_DIR)
    if not path.exists():
        raise HTTPException(status_code=404, detail="Thumbnail missing on disk")
    return FileResponse(path, media_type="image/png")


@app.delete("/api/videos/{video_id}")
def api_delete_video(video_id: str, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    for k in ("file_path", "thumbnail_path"):
        if vid.get(k):
            p = safe_resolve_path(vid[k], STORAGE_DIR)
            if p.exists():
                p.unlink()
    state["videos"] = [v for v in state["videos"] if v["video_id"] != video_id]
    save_state(state)
    return {"deleted": video_id}


# --- Safety & Approval ---
@app.post("/api/videos/{video_id}/safety-check")
def api_safety_check(video_id: str, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    story_dict = next((s for s in state["stories"] if s["story_id"] == vid.get("story_id")), None)
    if not story_dict:
        raise HTTPException(status_code=404, detail="Associated story not found")

    file_path = vid.get("file_path")
    probe = probe_video_file(Path(file_path)) if file_path and Path(file_path).exists() else {"valid": False}
    telugu_speech_ok = vid.get("narration_provider") in ("edge_tts", "gtts", "espeak_ng")
    srt_path = vid.get("subtitle_srt_path")
    subtitles_ok = bool(srt_path and Path(srt_path).exists() and any("\u0C00" <= ch <= "\u0C7F" for ch in Path(srt_path).read_text(encoding="utf-8")))

    report = run_child_safety_check(
        StoryJSONSchema.model_validate(story_dict),
        technical_valid=bool(probe.get("valid")),
        telugu_speech_verified=telugu_speech_ok,
        subtitles_verified=subtitles_ok,
    )
    vid["technical_valid"] = bool(probe.get("valid"))
    vid["safety_status"] = "passed" if report["overall_passed"] else "failed"
    if not report["overall_passed"]:
        reasons = "; ".join(f["detail"] for f in report.get("findings", []))
        vid["status"] = "FAILED"
        vid["current_step"] = f"Blocked: {reasons or 'Safety or technical validation failed'}"
    else:
        if vid.get("status") in ("FAILED", "SAFETY_REVIEW", "PENDING"):
            vid["status"] = "WAITING_APPROVAL"
        vid["current_step"] = "All safety & technical checks passed — ready for owner approval"

    state["safety_reports"][video_id] = report
    save_state(state)
    return report


@app.post("/api/videos/{video_id}/approve")
def api_approve_video(video_id: str, req: VideoApproveRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    safety = state.get("safety_reports", {}).get(video_id)
    if not safety or not safety.get("overall_passed"):
        raise HTTPException(status_code=400, detail="Cannot approve video that failed child safety or technical validation.")
    if not vid.get("file_path") or not Path(vid["file_path"]).exists():
        raise HTTPException(status_code=400, detail="Video MP4 file missing on disk.")
    probe = probe_video_file(Path(vid["file_path"]))
    if not probe.get("valid"):
        raise HTTPException(status_code=400, detail="Video failed FFprobe technical validation (1080x1920 H.264/AAC 45s required).")
    if vid.get("narration_provider") not in ("edge_tts", "gtts", "espeak_ng"):
        raise HTTPException(status_code=400, detail="Telugu speech narration is missing; regenerate video before approval.")

    file_hash = compute_sha256(Path(vid["file_path"]))
    approval = {
        "video_id": video_id,
        "approved_by": "owner",
        "decision": "approved",
        "file_hash_sha256": file_hash,
        "metadata_version": vid.get("metadata_version", 1),
        "destinations": req.destinations,
        "scheduled_publish_ist": req.scheduled_publish_ist,
        "notes": req.notes,
        "approved_at": datetime.now(timezone.utc).isoformat(),
    }
    vid["status"] = "APPROVED"
    vid["technical_valid"] = True
    vid["safety_status"] = "passed"
    vid["current_step"] = f"Approved by owner for {', '.join(req.destinations)}"
    vid["file_hash_sha256"] = file_hash
    state["approvals"][video_id] = approval
    if safety:
        safety["human_review_status"] = "approved"
    save_state(state)
    send_desktop_notification(f"approved_{video_id}", "Video Approved", f"{vid.get('title_telugu')} approved for {req.destinations}", "success", False)
    pikachu_scheduler.log_activity("video_approved", f"Approved {video_id} for {req.destinations}", "success")
    return approval


@app.post("/api/videos/{video_id}/reject")
def api_reject_video(video_id: str, req: VideoRejectRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    vid["status"] = "REJECTED"
    vid["current_step"] = f"Rejected by owner: {req.reason}"
    state["approvals"][video_id] = {
        "video_id": video_id,
        "decision": "rejected",
        "reason": req.reason,
        "rejected_at": datetime.now(timezone.utc).isoformat(),
    }
    save_state(state)
    pikachu_scheduler.log_activity("video_rejected", f"Rejected {video_id}: {req.reason}", "warning")
    return {"video_id": video_id, "status": "REJECTED", "reason": req.reason}


# --- YouTube OAuth & Status ---
@app.get("/api/youtube/auth")
def api_youtube_auth() -> dict[str, str]:
    return build_youtube_auth_url()


@app.get("/api/youtube/callback")
async def api_youtube_callback(code: str, state: str):
    info = await exchange_youtube_code(code, state)
    st = load_state()
    st["social_accounts"]["youtube"] = {
        "connected": True,
        "account_id": info["channel_id"],
        "account_name": info["channel_name"],
        "status": "connected",
        "statistics": info.get("statistics", {}),
    }
    save_state(st)
    return HTMLResponse(
        f"<html><body style='background:#070B18;color:#F8FAFC;font-family:sans-serif;padding:40px;text-align:center'>"
        f"<h2 style='color:#FACC15'>YouTube Channel Connected!</h2>"
        f"<p>Channel: <strong>{info['channel_name']}</strong> ({info['channel_id']})</p>"
        f"<p>You can close this tab and return to <strong>PIKACHU AI</strong>.</p>"
        f"</body></html>"
    )


@app.get("/api/youtube/status")
def api_youtube_status() -> dict[str, Any]:
    yt = dict(load_state()["social_accounts"]["youtube"])
    yt["restrictions"] = get_youtube_project_restrictions_info()
    return yt


class YouTubePublishRequest(BaseModel):
    video_id: str
    mode: Literal["public_now", "scheduled", "private_test"] = "public_now"
    scheduled_publish_ist: str | None = None
    confirm_publish: bool = False


class YouTubeChangeVisibilityRequest(BaseModel):
    video_id: str
    mode: Literal["public_now", "scheduled"] = "public_now"
    scheduled_publish_ist: str | None = None
    confirm_change: bool = False


@app.post("/api/youtube/publish")
async def api_youtube_publish(
    req: YouTubePublishRequest,
    background_tasks: BackgroundTasks,
    _actor: str = Depends(verify_local_api_token),
) -> dict[str, Any]:
    """
    Real YouTube Shorts publishing endpoint supporting:
      - public_now: privacyStatus='public', selfDeclaredMadeForKids=True
      - scheduled: privacyStatus='private' + publishAt (IST -> UTC), default 7:00 AM IST
      - private_test: privacyStatus='private', no publishAt, separate from 7 AM queue
    """
    if not req.confirm_publish:
        raise HTTPException(status_code=400, detail="Explicit owner confirmation (confirm_publish=true) is required.")
    if req.mode == "scheduled" and not req.scheduled_publish_ist:
        raise HTTPException(status_code=400, detail="scheduled_publish_ist is required for scheduled publishing.")

    state = load_state()
    yt = state["social_accounts"].get("youtube", {})
    if not yt.get("connected") or not yt.get("account_id"):
        raise HTTPException(status_code=400, detail="YouTube channel is not connected.")

    vid = next((v for v in state["videos"] if v["video_id"] == req.video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found.")

    existing_yt_id = vid.get("youtube_video_id") or vid.get("youtube_private_test_id")
    if existing_yt_id:
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate upload blocked: video already uploaded as YouTube ID {existing_yt_id}. Use Change Visibility instead.",
        )
    if _YT_UPLOAD_PROGRESS.get(req.video_id, {}).get("uploading"):
        raise HTTPException(status_code=409, detail="Upload already in progress for this video.")

    safety = state.get("safety_reports", {}).get(req.video_id)
    approval = state.get("approvals", {}).get(req.video_id)
    if not safety or not safety.get("overall_passed"):
        raise HTTPException(status_code=400, detail="Video has not passed mandatory child safety checks.")
    if not approval or approval.get("decision") != "approved" or vid.get("status") not in ("APPROVED", "SCHEDULED"):
        raise HTTPException(status_code=400, detail="Video must be explicitly APPROVED before publishing.")
    if vid.get("narration_provider") not in ("edge_tts", "gtts", "espeak_ng"):
        raise HTTPException(status_code=400, detail="Telugu speech narration is missing.")
    file_path = vid.get("file_path")
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=400, detail="Video MP4 file missing on disk.")
    if compute_sha256(Path(file_path)) != approval.get("file_hash_sha256"):
        raise HTTPException(status_code=400, detail="Video file changed after approval; re-approval required.")

    _YT_UPLOAD_PROGRESS[req.video_id] = {
        "video_id": req.video_id,
        "mode": req.mode,
        "uploading": True,
        "progress_pct": 1,
        "status_message": f"Starting YouTube resumable upload ({req.mode})...",
    }

    async def _run_publish():
        try:
            meta_yt = vid.get("metadata", {}).get("youtube", {})
            title = meta_yt.get("title") or vid.get("title_telugu") or vid.get("title_english")
            desc = meta_yt.get("description") or vid.get("title_english", "Telugu Kids Short")
            tags = meta_yt.get("tags") or ["TeluguKidsStories", "TeluguShorts", "KidsStories"]

            def _on_progress(sent: int, total: int):
                pct = max(1, min(95, int((sent / max(1, total)) * 95)))
                _YT_UPLOAD_PROGRESS[req.video_id] = {
                    "video_id": req.video_id,
                    "mode": req.mode,
                    "uploading": True,
                    "progress_pct": pct,
                    "bytes_sent": sent,
                    "bytes_total": total,
                    "status_message": f"Uploading to YouTube ({pct}%)...",
                }

            privacy = "public" if req.mode == "public_now" else "private"
            pub_at = req.scheduled_publish_ist if req.mode == "scheduled" else None

            up = await upload_youtube_short(
                channel_id=yt["account_id"],
                video_path=Path(file_path),
                title=title,
                description=desc,
                tags=tags,
                publish_at_ist=pub_at,
                privacy_status=privacy,
                progress_callback=_on_progress,
            )

            _YT_UPLOAD_PROGRESS[req.video_id]["status_message"] = "Verifying YouTube visibility & processing status..."
            verified = await verify_youtube_video_status(yt["account_id"], up["youtube_video_id"])
            actual_privacy = verified.get("privacy_status", privacy)
            target_status = (
                "PUBLISHED"
                if (req.mode == "public_now" and actual_privacy == "public")
                else ("SCHEDULED" if req.mode == "scheduled" else "APPROVED")
            )

            mysql_res = sync_youtube_upload_to_mysql(
                video_uuid=req.video_id,
                title_telugu=vid.get("title_telugu", ""),
                title_english=vid.get("title_english", ""),
                youtube_video_id=up["youtube_video_id"],
                youtube_url=up["youtube_url"],
                upload_status=verified.get("upload_status", "uploaded"),
                privacy_status=actual_privacy,
                processing_status=verified.get("processing_status", "processing"),
                is_private_test=(req.mode == "private_test"),
                target_status=target_status,
            )

            st = load_state()
            v_rec = next((v for v in st["videos"] if v["video_id"] == req.video_id), None)
            if v_rec:
                v_rec["youtube_video_id"] = up["youtube_video_id"]
                v_rec["youtube_url"] = up["youtube_url"]
                v_rec["youtube_studio_url"] = up["studio_url"]
                v_rec["youtube_privacy_status"] = actual_privacy
                v_rec["youtube_processing_status"] = verified.get("processing_status", "processing")
                v_rec["mysql_saved"] = mysql_res["mysql_saved"]
                v_rec["mysql_error"] = mysql_res.get("error")
                v_rec["status"] = target_status
                if req.mode == "private_test":
                    v_rec["youtube_private_test_id"] = up["youtube_video_id"]
                    v_rec["youtube_private_test_url"] = up["youtube_url"]
                else:
                    st["publishing_history"].insert(0, {
                        "video_id": req.video_id,
                        "platform": "youtube",
                        "mode": req.mode,
                        "youtube_video_id": up["youtube_video_id"],
                        "youtube_url": up["youtube_url"],
                        "privacy_status": actual_privacy,
                        "scheduled_publish_ist": pub_at,
                        "published_at_utc": datetime.now(timezone.utc).isoformat(),
                    })
                save_state(st)

            _YT_UPLOAD_PROGRESS[req.video_id] = {
                "video_id": req.video_id,
                "mode": req.mode,
                "uploading": False,
                "progress_pct": 100,
                "youtube_video_id": up["youtube_video_id"],
                "youtube_url": up["youtube_url"],
                "studio_url": up["studio_url"],
                "privacy_status": actual_privacy,
                "processing_status": verified.get("processing_status", "processing"),
                "self_declared_made_for_kids": verified.get("self_declared_made_for_kids", True),
                "mysql_saved": mysql_res["mysql_saved"],
                "mysql_error": mysql_res.get("error"),
                "status_message": f"YouTube {req.mode} complete! Verified privacy: {actual_privacy}",
            }
            pikachu_scheduler.log_activity(
                "youtube_publish",
                f"YouTube ({req.mode}) {up['youtube_video_id']} -> privacy={actual_privacy}",
                "success",
            )
        except Exception as exc:
            _YT_UPLOAD_PROGRESS[req.video_id] = {
                "video_id": req.video_id,
                "mode": req.mode,
                "uploading": False,
                "progress_pct": 0,
                "error": str(exc),
                "status_message": f"Publish failed: {exc}",
            }
            pikachu_scheduler.log_activity("youtube_publish_failed", str(exc), "error")

    background_tasks.add_task(_run_publish)
    return _YT_UPLOAD_PROGRESS[req.video_id]


@app.post("/api/youtube/change-visibility")
async def api_youtube_change_visibility(
    req: YouTubeChangeVisibilityRequest,
    _actor: str = Depends(verify_local_api_token),
) -> dict[str, Any]:
    """Change visibility of an already-uploaded private YouTube video to public or scheduled."""
    if not req.confirm_change:
        raise HTTPException(status_code=400, detail="Explicit confirmation (confirm_change=true) is required.")
    if req.mode == "scheduled" and not req.scheduled_publish_ist:
        raise HTTPException(status_code=400, detail="scheduled_publish_ist is required for scheduled mode.")

    state = load_state()
    yt = state["social_accounts"].get("youtube", {})
    if not yt.get("connected") or not yt.get("account_id"):
        raise HTTPException(status_code=400, detail="YouTube channel not connected.")

    vid = next((v for v in state["videos"] if v["video_id"] == req.video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found.")
    yt_id = vid.get("youtube_video_id") or vid.get("youtube_private_test_id")
    if not yt_id:
        raise HTTPException(status_code=400, detail="No existing YouTube video ID found for this video.")

    await update_youtube_video_visibility(
        channel_id=yt["account_id"],
        youtube_video_id=yt_id,
        privacy_status="public" if req.mode == "public_now" else "private",
        publish_at_ist=req.scheduled_publish_ist if req.mode == "scheduled" else None,
    )
    verified = await verify_youtube_video_status(yt["account_id"], yt_id)
    actual_privacy = verified.get("privacy_status", "public" if req.mode == "public_now" else "private")
    target_status = "PUBLISHED" if actual_privacy == "public" else "SCHEDULED"

    vid["youtube_video_id"] = yt_id
    vid["youtube_url"] = f"https://youtube.com/shorts/{yt_id}"
    vid["youtube_studio_url"] = f"https://studio.youtube.com/video/{yt_id}/edit"
    vid["youtube_privacy_status"] = actual_privacy
    vid["youtube_processing_status"] = verified.get("processing_status", "processed")
    vid["status"] = target_status
    state["publishing_history"].insert(0, {
        "video_id": req.video_id,
        "platform": "youtube",
        "mode": f"visibility_{req.mode}",
        "youtube_video_id": yt_id,
        "youtube_url": vid["youtube_url"],
        "privacy_status": actual_privacy,
        "published_at_utc": datetime.now(timezone.utc).isoformat(),
    })
    save_state(state)

    mysql_res = sync_youtube_upload_to_mysql(
        video_uuid=req.video_id,
        title_telugu=vid.get("title_telugu", ""),
        title_english=vid.get("title_english", ""),
        youtube_video_id=yt_id,
        youtube_url=vid["youtube_url"],
        upload_status=verified.get("upload_status", "processed"),
        privacy_status=actual_privacy,
        processing_status=verified.get("processing_status", "processed"),
        is_private_test=False,
        target_status=target_status,
    )

    result = {
        "video_id": req.video_id,
        "uploading": False,
        "progress_pct": 100,
        "youtube_video_id": yt_id,
        "youtube_url": vid["youtube_url"],
        "studio_url": vid["youtube_studio_url"],
        "privacy_status": actual_privacy,
        "processing_status": vid["youtube_processing_status"],
        "mysql_saved": mysql_res["mysql_saved"],
        "mysql_error": mysql_res.get("error"),
        "status_message": f"Visibility updated! Verified privacy: {actual_privacy}",
    }
    _YT_UPLOAD_PROGRESS[req.video_id] = result
    return result


class PrivateTestUploadRequest(BaseModel):
    video_id: str
    confirm_upload: bool = False


_YT_UPLOAD_PROGRESS: dict[str, dict[str, Any]] = {}


@app.get("/api/youtube/upload-status/{video_id}")
def api_youtube_upload_status(video_id: str) -> dict[str, Any]:
    if video_id in _YT_UPLOAD_PROGRESS:
        return _YT_UPLOAD_PROGRESS[video_id]
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")
    return {
        "video_id": video_id,
        "uploading": False,
        "progress_pct": 100 if vid.get("youtube_private_test_id") else 0,
        "youtube_video_id": vid.get("youtube_private_test_id") or vid.get("youtube_video_id"),
        "youtube_url": vid.get("youtube_private_test_url") or vid.get("youtube_url"),
        "studio_url": vid.get("youtube_studio_url"),
        "privacy_status": vid.get("youtube_privacy_status"),
        "processing_status": vid.get("youtube_processing_status"),
        "mysql_saved": vid.get("mysql_saved", False),
        "mysql_error": vid.get("mysql_error"),
    }


@app.post("/api/youtube/upload-private-test")
async def api_youtube_upload_private_test(
    req: PrivateTestUploadRequest,
    background_tasks: BackgroundTasks,
    _actor: str = Depends(verify_local_api_token),
) -> dict[str, Any]:
    """
    Upload an approved video as a PRIVATE YouTube Short test using the connected YouTube OAuth channel.
    - Requires explicit confirm_upload=True
    - Enforces all safety + technical + Telugu speech checks
    - Prevents duplicate uploads
    - Does NOT set publishAt and keeps separate from the daily 7:00 AM IST public queue
    - Does NOT depend on Instagram connection
    """
    if not req.confirm_upload:
        raise HTTPException(status_code=400, detail="Explicit owner confirmation (confirm_upload=true) is required.")

    state = load_state()
    yt = state["social_accounts"].get("youtube", {})
    if not yt.get("connected") or not yt.get("account_id"):
        raise HTTPException(status_code=400, detail="YouTube channel is not connected.")

    vid = next((v for v in state["videos"] if v["video_id"] == req.video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found.")

    if vid.get("youtube_private_test_id") or vid.get("youtube_video_id"):
        raise HTTPException(
            status_code=409,
            detail=f"Duplicate upload blocked: video already uploaded as YouTube ID {vid.get('youtube_private_test_id') or vid.get('youtube_video_id')}.",
        )
    if _YT_UPLOAD_PROGRESS.get(req.video_id, {}).get("uploading"):
        raise HTTPException(status_code=409, detail="Upload already in progress for this video.")

    safety = state.get("safety_reports", {}).get(req.video_id)
    approval = state.get("approvals", {}).get(req.video_id)
    if not safety or not safety.get("overall_passed"):
        raise HTTPException(status_code=400, detail="Video has not passed mandatory child safety checks.")
    if not approval or approval.get("decision") != "approved" or vid.get("status") not in ("APPROVED", "SCHEDULED"):
        raise HTTPException(status_code=400, detail="Video must be explicitly APPROVED before uploading.")
    if vid.get("narration_provider") not in ("edge_tts", "gtts", "espeak_ng"):
        raise HTTPException(status_code=400, detail="Telugu speech narration is missing.")
    file_path = vid.get("file_path")
    if not file_path or not Path(file_path).exists():
        raise HTTPException(status_code=400, detail="Video MP4 file missing on disk.")
    if compute_sha256(Path(file_path)) != approval.get("file_hash_sha256"):
        raise HTTPException(status_code=400, detail="Video file changed after approval; re-approval required.")

    _YT_UPLOAD_PROGRESS[req.video_id] = {
        "video_id": req.video_id,
        "uploading": True,
        "progress_pct": 1,
        "status_message": "Starting YouTube resumable upload...",
    }

    async def _run_upload():
        try:
            meta_yt = vid.get("metadata", {}).get("youtube", {})
            title = meta_yt.get("title") or vid.get("title_telugu") or vid.get("title_english")
            desc = meta_yt.get("description") or vid.get("title_english", "Telugu Kids Short")
            tags = meta_yt.get("tags") or ["TeluguKidsStories", "TeluguShorts", "KidsStories"]

            def _on_progress(sent: int, total: int):
                pct = max(1, min(95, int((sent / max(1, total)) * 95)))
                _YT_UPLOAD_PROGRESS[req.video_id] = {
                    "video_id": req.video_id,
                    "uploading": True,
                    "progress_pct": pct,
                    "bytes_sent": sent,
                    "bytes_total": total,
                    "status_message": f"Uploading to YouTube ({pct}%)...",
                }

            up = await upload_youtube_short(
                channel_id=yt["account_id"],
                video_path=Path(file_path),
                title=title,
                description=desc,
                tags=tags,
                publish_at_ist=None,
                privacy_status="private",
                progress_callback=_on_progress,
            )

            _YT_UPLOAD_PROGRESS[req.video_id]["status_message"] = "Verifying YouTube processing & privacy status..."
            verified = await verify_youtube_video_status(yt["account_id"], up["youtube_video_id"])

            mysql_res = sync_youtube_upload_to_mysql(
                video_uuid=req.video_id,
                title_telugu=vid.get("title_telugu", ""),
                title_english=vid.get("title_english", ""),
                youtube_video_id=up["youtube_video_id"],
                youtube_url=up["youtube_url"],
                upload_status=verified.get("upload_status", "uploaded"),
                privacy_status=verified.get("privacy_status", "private"),
                processing_status=verified.get("processing_status", "processing"),
                is_private_test=True,
            )

            st = load_state()
            v_rec = next((v for v in st["videos"] if v["video_id"] == req.video_id), None)
            if v_rec:
                v_rec["youtube_private_test_id"] = up["youtube_video_id"]
                v_rec["youtube_private_test_url"] = up["youtube_url"]
                v_rec["youtube_studio_url"] = up["studio_url"]
                v_rec["youtube_privacy_status"] = verified.get("privacy_status", "private")
                v_rec["youtube_processing_status"] = verified.get("processing_status", "processing")
                v_rec["mysql_saved"] = mysql_res["mysql_saved"]
                v_rec["mysql_error"] = mysql_res.get("error")
                save_state(st)

            _YT_UPLOAD_PROGRESS[req.video_id] = {
                "video_id": req.video_id,
                "uploading": False,
                "progress_pct": 100,
                "youtube_video_id": up["youtube_video_id"],
                "youtube_url": up["youtube_url"],
                "studio_url": up["studio_url"],
                "privacy_status": verified.get("privacy_status", "private"),
                "processing_status": verified.get("processing_status", "processing"),
                "self_declared_made_for_kids": verified.get("self_declared_made_for_kids", True),
                "mysql_saved": mysql_res["mysql_saved"],
                "mysql_error": mysql_res.get("error"),
                "status_message": "Private test upload complete & verified!",
            }
            pikachu_scheduler.log_activity(
                "youtube_private_test",
                f"Uploaded private test Short {up['youtube_video_id']} to {yt.get('account_name')}",
                "success",
            )
        except Exception as exc:
            _YT_UPLOAD_PROGRESS[req.video_id] = {
                "video_id": req.video_id,
                "uploading": False,
                "progress_pct": 0,
                "error": str(exc),
                "status_message": f"Upload failed: {exc}",
            }
            pikachu_scheduler.log_activity("youtube_private_test_failed", str(exc), "error")

    background_tasks.add_task(_run_upload)
    return _YT_UPLOAD_PROGRESS[req.video_id]


@app.post("/api/youtube/disconnect")
def api_youtube_disconnect(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    st = load_state()
    acc_id = st["social_accounts"]["youtube"].get("account_id")
    if acc_id:
        delete_platform_tokens("youtube", acc_id)
    st["social_accounts"]["youtube"] = {"connected": False, "account_id": None, "account_name": None, "status": "disconnected"}
    save_state(st)
    return {"disconnected": True}


# --- Publishing History ---
@app.post("/api/publishing/schedule")
def api_schedule_publishing(req: PublishScheduleRequest, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    vid = next((v for v in state["videos"] if v["video_id"] == req.video_id), None)
    if not vid:
        raise HTTPException(status_code=404, detail="Video not found")

    approval = state.get("approvals", {}).get(req.video_id)
    safety = state.get("safety_reports", {}).get(req.video_id)
    existing_keys = {j["publish_key"] for j in state.get("publishing_jobs", []) if j.get("status") != "cancelled"}
    publish_date_ist = req.scheduled_publish_ist[:10]

    created_jobs = []
    for plat in req.platforms:
        acc_id = state["social_accounts"].get(plat, {}).get("account_id") or "unconnected"
        pkey = build_publish_key(plat, acc_id, publish_date_ist, req.video_id)
        ok, reason = verify_publishing_preconditions(
            video=vid,
            approval=approval,
            safety_report=safety,
            existing_publish_keys=existing_keys,
            publish_key=pkey,
            emergency_paused=pikachu_scheduler.paused or pikachu_scheduler.emergency_stopped,
        )
        if not ok:
            raise HTTPException(status_code=400, detail=reason)

        job = {
            "job_id": f"pub_{uuid.uuid4().hex[:8]}",
            "publish_key": pkey,
            "video_id": req.video_id,
            "platform": plat,
            "scheduled_publish_ist": req.scheduled_publish_ist,
            "status": "scheduled",
            "created_at": datetime.now(timezone.utc).isoformat(),
        }
        state["publishing_jobs"].insert(0, job)
        created_jobs.append(job)

    vid["status"] = "SCHEDULED"
    save_state(state)
    return {"scheduled_jobs": created_jobs}


@app.post("/api/publishing/cancel")
def api_cancel_publishing(video_id: str, _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    for j in state.get("publishing_jobs", []):
        if j["video_id"] == video_id and j["status"] == "scheduled":
            j["status"] = "cancelled"
    vid = next((v for v in state["videos"] if v["video_id"] == video_id), None)
    if vid and vid["status"] == "SCHEDULED":
        vid["status"] = "APPROVED"
    save_state(state)
    return {"cancelled": video_id}


@app.get("/api/publishing/history")
def api_publishing_history() -> list[dict[str, Any]]:
    state = load_state()
    return state.get("publishing_jobs", []) + state.get("publishing_history", [])


# --- YouTube Analytics (strictly real API data, no fabricated numbers) ---
@app.get("/api/analytics/daily")
async def api_analytics_daily(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    yt = state["social_accounts"].get("youtube", {})
    if not yt.get("connected") or not yt.get("account_id"):
        return {
            "youtube": {
                "connected": False,
                "metrics_status": "YouTube channel not connected",
                "overview": {},
                "daily": [],
            }
        }
    overview = await fetch_youtube_channel_overview(yt["account_id"])
    if overview.get("available") and overview.get("statistics"):
        # Refresh cached channel stats for dashboard
        yt["statistics"] = {
            "subscriberCount": overview["statistics"]["subscriber_count"],
            "viewCount": overview["statistics"]["view_count"],
            "videoCount": overview["statistics"]["video_count"],
        }
        save_state(state)
    reports = await fetch_youtube_channel_analytics(yt["account_id"])
    return {
        "youtube": {
            "connected": True,
            "channel_name": yt.get("account_name"),
            "overview": overview.get("statistics", {}),
            "metrics_status": "ready" if reports.get("available") else reports.get("reason"),
            "daily": reports.get("rows", []),
        }
    }


@app.get("/api/analytics/weekly")
async def api_analytics_weekly() -> dict[str, Any]:
    return await api_analytics_daily()


@app.get("/api/analytics/monthly")
async def api_analytics_monthly() -> dict[str, Any]:
    return await api_analytics_daily()


# --- Automation Controls ---
@app.post("/api/automation/start")
async def api_automation_start(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    return pikachu_scheduler.start()


@app.post("/api/automation/pause")
async def api_automation_pause(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    return pikachu_scheduler.pause()


@app.post("/api/automation/stop")
async def api_automation_stop(_actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    return pikachu_scheduler.stop()


@app.get("/api/automation/status")
def api_automation_status() -> dict[str, Any]:
    return pikachu_scheduler.status()


@app.get("/api/automation/jobs")
def api_automation_jobs() -> list[dict[str, Any]]:
    return pikachu_scheduler.status()["jobs"]


# --- Settings & Logs ---
@app.get("/api/settings")
def api_get_settings() -> dict[str, Any]:
    return load_state().get("settings", {})


@app.put("/api/settings")
def api_update_settings(new_settings: dict[str, Any], _actor: str = Depends(verify_local_api_token)) -> dict[str, Any]:
    state = load_state()
    state["settings"].update(new_settings)
    save_state(state)
    return state["settings"]


@app.get("/api/logs")
def api_get_logs() -> dict[str, Any]:
    return {
        "activities": pikachu_scheduler.activity_logs,
        "notifications": get_notifications(),
    }
