"""
PIKACHU AI — Idempotent Publishing Manager (Section 18, 19, 20, 21, 33)
- Enforces unique daily publishing key: platform:account_id:YYYY-MM-DD:video_id
- Verifies approval record, file SHA-256 hash match, metadata_version match, and child safety pass
- Never publishes rejected, unreviewed, or modified-after-approval videos
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
import pytz

from app.utils.security import compute_sha256

IST = pytz.timezone("Asia/Kolkata")


def build_publish_key(platform: str, account_id: str, publish_date_ist: str, video_uuid: str) -> str:
    return f"{platform}:{account_id}:{publish_date_ist}:{video_uuid}"


def verify_publishing_preconditions(
    video: dict[str, Any],
    approval: dict[str, Any] | None,
    safety_report: dict[str, Any] | None,
    existing_publish_keys: set[str],
    publish_key: str,
    emergency_paused: bool = False,
) -> tuple[bool, str]:
    if emergency_paused:
        return False, "Global emergency pause is active."
    if publish_key in existing_publish_keys:
        return False, f"Duplicate publishing blocked for key {publish_key}."
    if not safety_report or not safety_report.get("overall_passed"):
        return False, "Child safety check has not passed."
    if not approval or approval.get("decision") != "approved":
        return False, "Explicit owner approval is required before publishing."
    if video.get("status") not in ("APPROVED", "SCHEDULED"):
        return False, f"Video status '{video.get('status')}' is not eligible for publishing."

    file_path = video.get("file_path")
    if not file_path or not Path(file_path).exists():
        return False, "Rendered video file not found on disk."

    current_hash = compute_sha256(Path(file_path))
    if current_hash != approval.get("file_hash_sha256"):
        return False, "Video file changed after approval; re-approval is required."
    if int(video.get("metadata_version", 1)) != int(approval.get("metadata_version", 1)):
        return False, "Metadata changed after approval; re-approval is required."

    return True, "OK"
