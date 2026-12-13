"""
PIKACHU AI — YouTube Data API & YouTube Analytics API Integration
Never fabricates statistics; returns explicit unavailable reason when disconnected or unauthorized.
"""
from __future__ import annotations

from datetime import datetime, timedelta, timezone
from typing import Any
import httpx

from integrations.oauth_manager import load_platform_tokens
from integrations.youtube_api import refresh_youtube_token


async def fetch_youtube_channel_overview(channel_id: str) -> dict[str, Any]:
    """Fetch real channel subscriberCount, viewCount, and videoCount from YouTube Data API v3."""
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens:
        return {"available": False, "reason": "YouTube channel not connected", "statistics": {}}

    access_token = tokens["access_token"]
    async with httpx.AsyncClient(timeout=15.0) as client:
        resp = await client.get(
            "https://www.googleapis.com/youtube/v3/channels",
            params={"part": "snippet,statistics", "id": channel_id},
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if resp.status_code == 401:
            access_token = await refresh_youtube_token(channel_id)
            resp = await client.get(
                "https://www.googleapis.com/youtube/v3/channels",
                params={"part": "snippet,statistics", "id": channel_id},
                headers={"Authorization": f"Bearer {access_token}"},
            )
        if resp.status_code != 200:
            return {"available": False, "reason": f"YouTube Data API returned {resp.status_code}", "statistics": {}}
        items = resp.json().get("items", [])
        if not items:
            return {"available": False, "reason": "Channel not found", "statistics": {}}
        stats = items[0].get("statistics", {})
        return {
            "available": True,
            "channel_name": items[0].get("snippet", {}).get("title"),
            "statistics": {
                "subscriber_count": int(stats.get("subscriberCount", 0)),
                "view_count": int(stats.get("viewCount", 0)),
                "video_count": int(stats.get("videoCount", 0)),
            },
        }


async def fetch_youtube_channel_analytics(
    channel_id: str,
    start_date: str | None = None,
    end_date: str | None = None,
) -> dict[str, Any]:
    tokens = load_platform_tokens("youtube", channel_id)
    if not tokens:
        return {"available": False, "reason": "YouTube channel not connected", "rows": []}

    today = datetime.now(timezone.utc).date()
    end_d = end_date or today.isoformat()
    start_d = start_date or (today - timedelta(days=30)).isoformat()

    access_token = tokens["access_token"]
    async with httpx.AsyncClient(timeout=20.0) as client:
        resp = await client.get(
            "https://youtubeanalytics.googleapis.com/v2/reports",
            params={
                "ids": f"channel=={channel_id}",
                "startDate": start_d,
                "endDate": end_d,
                "metrics": "views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained",
                "dimensions": "day",
                "sort": "day",
            },
            headers={"Authorization": f"Bearer {access_token}"},
        )
        if resp.status_code == 401:
            access_token = await refresh_youtube_token(channel_id)
            resp = await client.get(
                "https://youtubeanalytics.googleapis.com/v2/reports",
                params={
                    "ids": f"channel=={channel_id}",
                    "startDate": start_d,
                    "endDate": end_d,
                    "metrics": "views,estimatedMinutesWatched,averageViewDuration,likes,subscribersGained",
                    "dimensions": "day",
                    "sort": "day",
                },
                headers={"Authorization": f"Bearer {access_token}"},
            )
        if resp.status_code != 200:
            return {"available": False, "reason": f"YouTube Analytics API returned {resp.status_code}", "rows": []}

        payload = resp.json()
        headers = [c.get("name") for c in payload.get("columnHeaders", [])]
        rows = [dict(zip(headers, r)) for r in payload.get("rows", [])]
        return {"available": True, "reason": None, "rows": rows}
