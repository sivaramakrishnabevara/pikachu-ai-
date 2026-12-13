"""
PIKACHU AI — Official YouTube Data API v3 Integration (Section 20)
- Google OAuth 2.0 with PKCE
- Resumable upload via videos.insert
- selfDeclaredMadeForKids = True, comments disabled workflow
- Scheduled publishing via privacyStatus='private' + publishAt (IST -> UTC)
"""
from __future__ import annotations

from datetime import datetime, timezone
from pathlib import Path
from typing import Any
from urllib.parse import urlencode
import pytz
import httpx

from app.config import get_settings
from integrations.oauth_manager import (
    create_oauth_state,
    load_platform_tokens,
    save_platform_tokens,
    verify_oauth_state,
)

YOUTUBE_SCOPES = [
    "https://www.googleapis.com/auth/youtube.upload",
    "https://www.googleapis.com/auth/youtube.readonly",
    "https://www.googleapis.com/auth/yt-analytics.readonly",
]

IST = pytz.timezone("Asia/Kolkata")


def ist_to_utc_iso(ist_dt_str: str) -> str:
    """Convert an Asia/Kolkata datetime string (e.g. 2026-12-14T07:00:00+05:30) to UTC ISO-8601 Z."""
    dt = datetime.fromisoformat(ist_dt_str)
    if dt.tzinfo is None:
        dt = IST.localize(dt)
    utc_dt = dt.astimezone(timezone.utc)
    return utc_dt.strftime("%Y-%m-%dT%H:%M:%SZ")


def build_youtube_auth_url() -> dict[str, str]:
    settings = get_settings()
    if not settings.youtube_client_id:
        return {
            "configured": "false",
            "auth_url": "",
            "missing": "YOUTUBE_CLIENT_ID and YOUTUBE_CLIENT_SECRET must be set in backend/.env",
        }
    pkce = create_oauth_state("youtube", use_pkce=True)
    params = {
        "client_id": settings.youtube_client_id,
        "redirect_uri": settings.youtube_redirect_uri,
        "response_type": "code",
        "scope": " ".join(YOUTUBE_SCOPES),
        "access_type": "offline",
        "prompt": "consent",
        "state": pkce["state"],
        "code_challenge": pkce["code_challenge"],
        "code_challenge_method": "S256",
    }
    return {
        "configured": "true",
        "auth_url": f"https://accounts.google.com/o/oauth2/v2/auth?{urlencode(params)}",
        "state": pkce["state"],
    }


async def exchange_youtube_code(code: str, state: str) -> dict[str, Any]:
    settings = get_settings()
    entry = verify_oauth_state(state, "youtube")
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "code": code,
                "client_id": settings.youtube_client_id,
                "client_secret": settings.youtube_client_secret,
                "redirect_uri": settings.youtube_redirect_uri,
                "grant_type": "authorization_code",
                "code_verifier": entry["code_verifier"],
            },
        )
        resp.raise_for_status()
        tokens = resp.json()

        # Fetch channel info
        ch_resp = await client.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "snippet,statistics", "mine": "true"},
            headers={"Authorization": f"Bearer {tokens['access_token']}"},
        )
        ch_resp.raise_for_status()
        items = ch_resp.json().get("items", [])
        if not items:
            raise RuntimeError("No YouTube channel found on authenticated Google account")
        channel = items[0]
        channel_id = channel["id"]
        channel_name = channel["snippet"]["title"]

        save_platform_tokens("youtube", channel_id, tokens)
        return {
            "channel_id": channel_id,
            "channel_name": channel_name,
            "statistics": channel.get("statistics", {}),
            "scopes": YOUTUBE_SCOPES,
        }


async def refresh_youtube_token(channel_id: str) -> str:
    settings = get_settings()
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens or "refresh_token" not in tokens:
        raise RuntimeError("YouTube refresh token missing; please reconnect YouTube channel.")
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.post(
            "https://oauth2.googleapis.com/token",
            data={
                "client_id": settings.youtube_client_id,
                "client_secret": settings.youtube_client_secret,
                "refresh_token": tokens["refresh_token"],
                "grant_type": "refresh_token",
            },
        )
        resp.raise_for_status()
        new_tokens = resp.json()
        tokens["access_token"] = new_tokens["access_token"]
        if "expires_in" in new_tokens:
            tokens["expires_in"] = new_tokens["expires_in"]
        save_platform_tokens("youtube", channel_id, tokens)
        return tokens["access_token"]


async def upload_youtube_short(
    channel_id: str,
    video_path: Path,
    title: str,
    description: str,
    tags: list[str],
    publish_at_ist: str | None = None,
    privacy_status: str = "private",
    progress_callback: Any = None,
) -> dict[str, Any]:
    """
    Upload approved vertical video using official YouTube Data API v3 resumable upload.
    Always sets selfDeclaredMadeForKids=True.
    For private test uploads, privacy_status='private' and publish_at_ist is None (no publishAt).
    """
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens:
        raise RuntimeError("YouTube channel not connected.")
    access_token = tokens["access_token"]

    status_block: dict[str, Any] = {
        "privacyStatus": privacy_status,
        "selfDeclaredMadeForKids": True,
    }
    if publish_at_ist:
        status_block["publishAt"] = ist_to_utc_iso(publish_at_ist)

    metadata = {
        "snippet": {
            "title": title[:100],
            "description": description[:5000],
            "tags": tags[:15],
            "categoryId": "1",  # Film & Animation
            "defaultLanguage": "te",
            "defaultAudioLanguage": "te",
        },
        "status": status_block,
    }

    file_size = video_path.stat().st_size
    chunk_size = 512 * 1024  # 512 KB chunks for real progress reporting
    async with httpx.AsyncClient(timeout=120.0) as client:
        init_resp = await client.post(
            "https://www.googleapis.com/upload/youtube/v3/videos",
            params={"uploadType": "resumable", "part": "snippet,status"},
            headers={
                "Authorization": f"Bearer {access_token}",
                "Content-Type": "application/json; charset=UTF-8",
                "X-Upload-Content-Length": str(file_size),
                "X-Upload-Content-Type": "video/mp4",
            },
            json=metadata,
        )
        if init_resp.status_code == 401:
            access_token = await refresh_youtube_token(channel_id)
            init_resp = await client.post(
                "https://www.googleapis.com/upload/youtube/v3/videos",
                params={"uploadType": "resumable", "part": "snippet,status"},
                headers={
                    "Authorization": f"Bearer {access_token}",
                    "Content-Type": "application/json; charset=UTF-8",
                    "X-Upload-Content-Length": str(file_size),
                    "X-Upload-Content-Type": "video/mp4",
                },
                json=metadata,
            )
        init_resp.raise_for_status()
        upload_url = init_resp.headers["Location"]

        # Chunked resumable upload for real byte-level progress
        result: dict[str, Any] | None = None
        offset = 0
        with open(video_path, "rb") as f:
            while offset < file_size:
                chunk = f.read(chunk_size)
                if not chunk:
                    break
                end_byte = offset + len(chunk) - 1
                up_resp = await client.put(
                    upload_url,
                    headers={
                        "Authorization": f"Bearer {access_token}",
                        "Content-Length": str(len(chunk)),
                        "Content-Range": f"bytes {offset}-{end_byte}/{file_size}",
                        "Content-Type": "video/mp4",
                    },
                    content=chunk,
                )
                offset += len(chunk)
                if progress_callback:
                    progress_callback(offset, file_size)
                if up_resp.status_code in (200, 201):
                    result = up_resp.json()
                    break
                elif up_resp.status_code != 308:
                    up_resp.raise_for_status()

        if not result:
            raise RuntimeError("YouTube resumable upload completed without video response.")

        vid_id = result["id"]
        return {
            "youtube_video_id": vid_id,
            "youtube_url": f"https://youtube.com/shorts/{vid_id}",
            "studio_url": f"https://studio.youtube.com/video/{vid_id}/edit",
            "status": result.get("status", {}),
        }


async def verify_youtube_video_status(channel_id: str, youtube_video_id: str) -> dict[str, Any]:
    """Retrieve actual privacy and processing status from YouTube Data API v3 after upload."""
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens:
        raise RuntimeError("YouTube channel not connected.")
    access_token = tokens["access_token"]
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "status,processingDetails", "id": youtube_video_id},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if resp.status_code == 401:
            access_token = await refresh_youtube_token(channel_id)
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/videos",
                params={"part": "status,processingDetails", "id": youtube_video_id},
                headers={"Authorization": f"Bearer {access_token}"},
            )
        resp.raise_for_status()
        items = resp.json().get("items", [])
        if not items:
            return {"found": False, "youtube_video_id": youtube_video_id}
        item = items[0]
        st = item.get("status", {})
        proc = item.get("processingDetails", {})
        return {
            "found": True,
            "youtube_video_id": youtube_video_id,
            "privacy_status": st.get("privacyStatus"),
            "upload_status": st.get("uploadStatus"),
            "self_declared_made_for_kids": st.get("selfDeclaredMadeForKids"),
            "processing_status": proc.get("processingStatus", st.get("uploadStatus")),
        }


async def update_youtube_video_visibility(
    channel_id: str,
    youtube_video_id: str,
    privacy_status: str = "public",
    publish_at_ist: str | None = None,
) -> dict[str, Any]:
    """
    Update visibility (e.g. private -> public or private -> scheduled publishAt) of an already-uploaded
    YouTube video without creating a duplicate upload.
    """
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens:
        raise RuntimeError("YouTube channel not connected.")
    access_token = tokens["access_token"]

    status_block: dict[str, Any] = {
        "privacyStatus": "private" if publish_at_ist else privacy_status,
        "selfDeclaredMadeForKids": True,
    }
    if publish_at_ist:
        status_block["publishAt"] = ist_to_utc_iso(publish_at_ist)

    body = {"id": youtube_video_id, "status": status_block}

    async with httpx.AsyncClient(timeout=30.0) as client:
        resp = await client.put(
            "https://www.googleapis.com/youtube/v3/videos",
            params={"part": "status"},
            headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
            json=body,
        )
        if resp.status_code == 401:
            access_token = await refresh_youtube_token(channel_id)
            resp = await client.put(
                "https://www.googleapis.com/youtube/v3/videos",
                params={"part": "status"},
                headers={"Authorization": f"Bearer {access_token}", "Content-Type": "application/json"},
                json=body,
            )
        resp.raise_for_status()
        data = resp.json()
        return {
            "youtube_video_id": youtube_video_id,
            "youtube_url": f"https://youtube.com/shorts/{youtube_video_id}",
            "studio_url": f"https://studio.youtube.com/video/{youtube_video_id}/edit",
            "status": data.get("status", {}),
        }


def get_youtube_project_restrictions_info() -> dict[str, Any]:
    """
    Current official YouTube Data API v3 documentation note:
    - Public, scheduled (private + publishAt), and private uploads are supported via videos.insert.
    - Unaudited Google Cloud API projects created after July 28, 2020 may be limited by YouTube
      to private uploads until Google's YouTube API Services compliance audit is completed.
    """
    return {
        "public_publishing_supported": True,
        "private_test_supported": True,
        "scheduled_publishing_supported": True,
        "note": (
            "Supports Publish Now (public), Schedule Publishing (private + publishAt in UTC), and Private Test Upload. "
            "If your Google Cloud project has not completed YouTube API Services compliance verification, "
            "YouTube may restrict API uploads to private visibility."
        ),
    }
