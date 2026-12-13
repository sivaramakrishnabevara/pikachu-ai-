"""
PIKACHU AI — Local MySQL Persistence Helper
Syncs video records, safety reports, approvals, and YouTube upload metadata to local MySQL 8.0+
when MYSQL_PASSWORD is configured and MySQL is reachable. Never fabricates MySQL success.
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any

from sqlalchemy import text

from app.database import db_session


def sync_youtube_upload_to_mysql(
    video_uuid: str,
    title_telugu: str,
    title_english: str,
    youtube_video_id: str,
    youtube_url: str,
    upload_status: str,
    privacy_status: str,
    processing_status: str | None = None,
    is_private_test: bool = True,
    target_status: str | None = None,
) -> dict[str, Any]:
    """
    Persist YouTube video ID, URL, and upload status to local MySQL `videos` & `audit_logs`
    if MySQL is reachable. Returns honest status dict.
    """
    final_status = target_status or ("APPROVED" if is_private_test else "PUBLISHED")
    try:
        with db_session() as db:
            res = db.execute(
                text(
                    "UPDATE videos SET youtube_video_id = :yid, youtube_url = :yurl, "
                    "status = :st, updated_at = :now WHERE video_uuid = :vuuid"
                ),
                {
                    "yid": youtube_video_id,
                    "yurl": youtube_url,
                    "st": final_status,
                    "now": datetime.now(timezone.utc),
                    "vuuid": video_uuid,
                },
            )
            db.execute(
                text(
                    "INSERT INTO audit_logs (actor, action, entity_type, entity_id, details_json) "
                    "VALUES (:actor, :action, :etype, :eid, :details)"
                ),
                {
                    "actor": "owner",
                    "action": "youtube_private_test_upload" if is_private_test else "youtube_upload",
                    "entity_type": "video",
                    "entity_id": video_uuid,
                    "details": (
                        f'{{"youtube_video_id": "{youtube_video_id}", '
                        f'"youtube_url": "{youtube_url}", '
                        f'"privacy_status": "{privacy_status}", '
                        f'"processing_status": "{processing_status or upload_status}", '
                        f'"title_english": "{title_english}"}}'
                    ),
                },
            )
            return {
                "mysql_saved": True,
                "rows_updated": res.rowcount,
                "error": None,
            }
    except Exception as exc:
        return {
            "mysql_saved": False,
            "rows_updated": 0,
            "error": str(exc),
        }
