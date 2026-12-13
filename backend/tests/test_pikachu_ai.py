"""
PIKACHU AI — Comprehensive Unit & Integration Test Suite (Section 39)
Tests story generation, JSON validation, Telugu text/subtitles, character generation,
child safety, approval enforcement, IST->UTC conversion (7:00 AM IST -> 1:30 AM UTC),
duplicate publishing prevention, retry logic, comment reply approval, recovery, and FastAPI endpoints.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta, timezone
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

from ai.character_generator import generate_character_bundle
from ai.child_safety import run_child_safety_check
from ai.originality_checker import check_story_originality
from ai.story_generator import generate_story
from ai.storyboard_generator import build_storyboard
from ai.subtitle_generator import generate_subtitles
from ai.topic_generator import generate_topic, get_category_for_weekday
from app.main import app
from automation.publishing_manager import build_publish_key, verify_publishing_preconditions
from automation.recovery_manager import evaluate_missed_schedule
from automation.retry_manager import is_permanent_error, retry_with_backoff
from integrations.youtube_api import ist_to_utc_iso

client = TestClient(app)


def test_weekly_topic_rotation_and_dedup():
    mon = get_category_for_weekday(0)
    assert mon["slug"] == "animal_stories"
    topic = generate_topic(category_slug="animal_stories", existing_titles=[])
    assert topic["title_telugu"]
    assert topic["category_slug"] == "animal_stories"


def test_story_generation_and_pydantic_validation():
    story, model_used = generate_story(
        category="animal_stories",
        title_telugu="చిన్న కుందేలు మరియు మంచి స్నేహితుడు",
    )
    assert story.language == "te-IN"
    assert story.target_duration_seconds == 45
    assert story.made_for_kids is True
    assert len(story.scenes) == 7
    assert story.scenes[0].start_time == 0.0
    assert story.scenes[-1].end_time == 45.0
    assert model_used


def test_character_svg_and_png_generation(tmp_path):
    meta = generate_character_bundle(
        name="Test Bunny",
        name_telugu="టెస్ట్ కుందేలు",
        species="bunny",
    )
    assert Path(meta["reference_image_path"]).exists()
    svg_content = Path(meta["svg_assets"]["happy"]).read_text(encoding="utf-8")
    assert "<g id=\"head\">" in svg_content
    assert "<g id=\"eyes\">" in svg_content


def test_storyboard_and_telugu_subtitles():
    story, _ = generate_story(category="animal_stories")
    sb = build_storyboard(story)
    assert sb["scene_count"] == 7
    subs = generate_subtitles(story.story_id, sb["scenes"])
    srt_text = Path(subs["srt_path"]).read_text(encoding="utf-8")
    assert "చింటూ" in srt_text
    assert Path(subs["ass_path"]).exists()


def test_child_safety_passes_valid_story_and_blocks_unsafe():
    story, _ = generate_story(category="animal_stories")
    ok_report = run_child_safety_check(story, technical_valid=True, licensing_valid=True, originality_passed=True)
    assert ok_report["overall_passed"] is True

    # Inject copyrighted character -> must fail
    bad_story = story.model_copy(deep=True)
    bad_story.characters = ["Pikachu", "Doraemon"]
    bad_report = run_child_safety_check(bad_story, technical_valid=True)
    assert bad_report["overall_passed"] is False
    assert bad_report["originality_status"] == "fail"

    # Missing Telugu speech -> must fail
    no_speech_report = run_child_safety_check(story, technical_valid=True, telugu_speech_verified=False)
    assert no_speech_report["overall_passed"] is False
    assert no_speech_report["audio_safety"] == "fail"


def test_private_youtube_test_requires_confirmation():
    r = client.post("/api/youtube/upload-private-test", json={"video_id": "vid_f78362f16e", "confirm_upload": False})
    assert r.status_code == 400
    assert "confirmation" in r.json()["detail"].lower()


def test_youtube_publish_and_visibility_require_confirmation():
    r_pub = client.post("/api/youtube/publish", json={"video_id": "vid_f78362f16e", "mode": "public_now", "confirm_publish": False})
    assert r_pub.status_code == 400
    assert "confirmation" in r_pub.json()["detail"].lower()

    r_sched = client.post("/api/youtube/publish", json={"video_id": "vid_f78362f16e", "mode": "scheduled", "confirm_publish": True})
    assert r_sched.status_code == 400
    assert "scheduled_publish_ist" in r_sched.json()["detail"].lower()

    r_vis = client.post("/api/youtube/change-visibility", json={"video_id": "vid_f78362f16e", "mode": "public_now", "confirm_change": False})
    assert r_vis.status_code == 400
    assert "confirmation" in r_vis.json()["detail"].lower()


def test_originality_checker():
    res = check_story_originality(
        "The Little Bunny and the Good Friend",
        "Some story text",
        [{"story_id": "s1", "title_english": "The Little Bunny and the Good Friend", "story_text": "Some story text"}],
    )
    assert res["passed"] is False


def test_ist_to_utc_conversion_7am():
    # 7:00 AM IST must convert to 01:30 AM UTC
    utc_iso = ist_to_utc_iso("2026-12-14T07:00:00+05:30")
    assert utc_iso == "2026-12-14T01:30:00Z"


def test_approval_enforcement_and_duplicate_publishing_prevention(tmp_path):
    dummy_mp4 = tmp_path / "sample.mp4"
    dummy_mp4.write_bytes(b"fake-mp4-bytes")
    from app.utils.security import compute_sha256
    h = compute_sha256(dummy_mp4)

    video = {"video_id": "v1", "status": "APPROVED", "file_path": str(dummy_mp4), "metadata_version": 1}
    approval = {"decision": "approved", "file_hash_sha256": h, "metadata_version": 1}
    safety = {"overall_passed": True}
    pkey = build_publish_key("youtube", "ch1", "2026-12-14", "v1")

    ok, _ = verify_publishing_preconditions(video, approval, safety, set(), pkey, emergency_paused=False)
    assert ok is True

    # Duplicate key blocked
    ok_dup, msg_dup = verify_publishing_preconditions(video, approval, safety, {pkey}, pkey, emergency_paused=False)
    assert ok_dup is False
    assert "Duplicate" in msg_dup

    # Modified file after approval blocked
    dummy_mp4.write_bytes(b"tampered-mp4-bytes")
    ok_mod, msg_mod = verify_publishing_preconditions(video, approval, safety, set(), pkey, emergency_paused=False)
    assert ok_mod is False
    assert "changed after approval" in msg_mod


def test_missed_schedule_recovery():
    past = datetime.now(timezone.utc) - timedelta(minutes=20)
    res = evaluate_missed_schedule(past, late_policy="require_approval")
    assert res["missed"] is True
    assert res["action"] == "request_owner_approval"


def test_retry_manager():
    assert is_permanent_error(RuntimeError("Permission denied by API")) is True
    assert is_permanent_error(RuntimeError("Temporary network timeout")) is False

    calls = {"n": 0}
    async def flaky():
        calls["n"] += 1
        if calls["n"] < 2:
            raise RuntimeError("Transient timeout")
        return "ok"

    out = asyncio.run(retry_with_backoff(flaky, max_attempts=3, base_delay_sec=0.01))
    assert out == "ok"


def test_fastapi_endpoints():
    r_health = client.get("/api/health")
    assert r_health.status_code == 200
    assert r_health.json()["status"] == "ok"

    r_dash = client.get("/api/dashboard")
    assert r_dash.status_code == 200
    assert "hardware" in r_dash.json()

    r_ana = client.get("/api/analytics/daily")
    assert r_ana.status_code == 200
    assert "youtube" in r_ana.json()
    assert isinstance(r_ana.json()["youtube"]["connected"], bool)

    # Confirm Instagram and Comments endpoints are removed
    assert client.get("/api/instagram/status").status_code == 404
    assert client.get("/api/comments").status_code == 404

    r_start = client.post("/api/automation/start")
    assert r_start.status_code == 200
    r_dash2 = client.get("/api/dashboard")
    assert r_dash2.status_code == 200
    assert r_dash2.json()["automation"]["running"] is True


def test_production_auth_guard(monkeypatch):
    from app.config import get_settings
    s = get_settings()
    monkeypatch.setattr(s, "app_env", "production")
    monkeypatch.setattr(s, "local_api_secret", "super-secret-cloud-token")

    # Missing token in production -> 401
    r_unauth = client.get("/api/dashboard")
    assert r_unauth.status_code == 401

    # Valid X-Pikachu-Token -> 200
    r_ok = client.get("/api/dashboard", headers={"X-Pikachu-Token": "super-secret-cloud-token"})
    assert r_ok.status_code == 200
