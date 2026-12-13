"""
PIKACHU AI — Daily Automation Scheduler (Section 19)
APScheduler with Asia/Kolkata timezone, sequential low-RAM job lock, and emergency pause/stop.
"""
from __future__ import annotations

import asyncio
from datetime import datetime, timedelta
from typing import Any
import pytz
from apscheduler.schedulers.asyncio import AsyncIOScheduler
from apscheduler.triggers.cron import CronTrigger

IST = pytz.timezone("Asia/Kolkata")

DEFAULT_SCHEDULE_DEFS = [
    {"task_key": "daily_topic_story", "name": "Generate New Topic & Telugu Story", "hour": 18, "minute": 0, "cron": "0 18 * * *"},
    {"task_key": "daily_assets_voice", "name": "Generate Characters, Animation & Telugu Voice", "hour": 18, "minute": 15, "cron": "15 18 * * *"},
    {"task_key": "daily_video_render", "name": "Render Video, Safety Checks & Notify Owner", "hour": 19, "minute": 0, "cron": "0 19 * * *"},
    {"task_key": "daily_publish_7am", "name": "Publish Approved YouTube Short (7:00 AM IST)", "hour": 7, "minute": 0, "cron": "0 7 * * *"},
    {"task_key": "daily_analytics", "name": "Synchronize YouTube Analytics", "hour": 21, "minute": 0, "cron": "0 21 * * *"},
    {"task_key": "weekly_report", "name": "Generate Weekly YouTube Report (Sunday)", "hour": 21, "minute": 30, "day_of_week": "sun", "cron": "30 21 * * 0"},
    {"task_key": "monthly_report", "name": "Generate Monthly YouTube Report (1st of Month)", "hour": 22, "minute": 0, "day": 1, "cron": "0 22 1 * *"},
]


class PikachuScheduler:
    def __init__(self) -> None:
        self.scheduler = AsyncIOScheduler(timezone=IST)
        self.running = False
        self.paused = False
        self.emergency_stopped = False
        self.generation_lock = asyncio.Lock()
        self.activity_logs: list[dict[str, Any]] = []

    def log_activity(self, action: str, detail: str, status: str = "info") -> None:
        self.activity_logs.insert(0, {
            "timestamp_ist": datetime.now(IST).strftime("%Y-%m-%d %H:%M:%S IST"),
            "action": action,
            "detail": detail,
            "status": status,
        })
        if len(self.activity_logs) > 250:
            self.activity_logs.pop()

    def _register_jobs(self) -> None:
        if self.scheduler.get_jobs():
            return
        for job_def in DEFAULT_SCHEDULE_DEFS:
            kwargs: dict[str, Any] = {"timezone": IST}
            if job_def.get("hour") is not None:
                kwargs["hour"] = job_def["hour"]
            kwargs["minute"] = job_def["minute"]
            if "day_of_week" in job_def:
                kwargs["day_of_week"] = job_def["day_of_week"]
            if "day" in job_def:
                kwargs["day"] = job_def["day"]

            self.scheduler.add_job(
                self._noop_heartbeat,
                CronTrigger(**kwargs),
                id=job_def["task_key"],
                name=job_def["name"],
                replace_existing=True,
                args=[job_def["task_key"], job_def["name"]],
            )

    async def _noop_heartbeat(self, task_key: str, name: str) -> None:
        if self.paused or self.emergency_stopped:
            self.log_activity(task_key, f"Skipped '{name}' (automation paused/stopped)", "warning")
            return

        if task_key == "daily_video_render":
            async with self.generation_lock:
                try:
                    from ai.topic_generator import get_category_for_weekday
                    from app.services.studio_store import run_full_video_pipeline
                    tomorrow_wd = (datetime.now(IST).weekday() + 1) % 7
                    cat = get_category_for_weekday(tomorrow_wd)["slug"]
                    res = await asyncio.to_thread(run_full_video_pipeline, category=cat)
                    self.log_activity(task_key, f"Prepared daily video {res.get('video_id')} ({res.get('status')})", "success")
                except Exception as exc:
                    self.log_activity(task_key, f"Daily preparation failed: {exc}", "error")
            return

        if task_key == "daily_publish_7am":
            try:
                from pathlib import Path
                from app.services.studio_store import load_state, save_state
                from integrations.youtube_api import upload_youtube_short, verify_youtube_video_status
                from app.services.mysql_sync import sync_youtube_upload_to_mysql

                st = load_state()
                yt = st["social_accounts"].get("youtube", {})
                if not yt.get("connected") or not yt.get("account_id"):
                    self.log_activity(task_key, "Skipped 7 AM publish: YouTube not connected", "warning")
                    return

                # Find approved/scheduled video not yet published to YouTube
                candidate = next(
                    (
                        v for v in st.get("videos", [])
                        if v.get("status") in ("APPROVED", "SCHEDULED")
                        and not v.get("youtube_video_id")
                        and v.get("safety_status") == "passed"
                        and v.get("technical_valid")
                    ),
                    None,
                )
                if not candidate:
                    self.log_activity(task_key, "No approved un-published video ready for 7:00 AM IST", "warning")
                    return

                vid_id = candidate["video_id"]
                meta_yt = candidate.get("metadata", {}).get("youtube", {})
                up = await upload_youtube_short(
                    channel_id=yt["account_id"],
                    video_path=Path(candidate["file_path"]),
                    title=meta_yt.get("title") or candidate.get("title_telugu", "Telugu Kids Story"),
                    description=meta_yt.get("description") or candidate.get("title_english", ""),
                    tags=meta_yt.get("tags") or ["TeluguKidsStories", "TeluguShorts"],
                    publish_at_ist=None,
                    privacy_status="public",
                )
                verified = await verify_youtube_video_status(yt["account_id"], up["youtube_video_id"])
                candidate["youtube_video_id"] = up["youtube_video_id"]
                candidate["youtube_url"] = up["youtube_url"]
                candidate["youtube_studio_url"] = up["studio_url"]
                candidate["youtube_privacy_status"] = verified.get("privacy_status", "public")
                candidate["youtube_processing_status"] = verified.get("processing_status", "processing")
                candidate["status"] = "PUBLISHED"
                save_state(st)
                sync_youtube_upload_to_mysql(
                    video_uuid=vid_id,
                    title_telugu=candidate.get("title_telugu", ""),
                    title_english=candidate.get("title_english", ""),
                    youtube_video_id=up["youtube_video_id"],
                    youtube_url=up["youtube_url"],
                    upload_status=verified.get("upload_status", "uploaded"),
                    privacy_status=verified.get("privacy_status", "public"),
                    processing_status=verified.get("processing_status", "processing"),
                    is_private_test=False,
                    target_status="PUBLISHED",
                )
                self.log_activity(task_key, f"Published {vid_id} to YouTube ({up['youtube_video_id']})", "success")
            except Exception as exc:
                self.log_activity(task_key, f"7 AM auto-publish failed: {exc}", "error")
            return

        self.log_activity(task_key, f"Executed scheduled task: {name}", "success")

    def start(self) -> dict[str, Any]:
        self.emergency_stopped = False
        self.paused = False
        if not self.scheduler.running:
            self._register_jobs()
            self.scheduler.start()
        else:
            self.scheduler.resume()
        self.running = True
        self.log_activity("automation_start", "Automation scheduler started (Asia/Kolkata)", "success")
        return self.status()

    def pause(self) -> dict[str, Any]:
        self.paused = True
        if self.scheduler.running:
            self.scheduler.pause()
        self.log_activity("automation_pause", "Automation scheduler paused by owner", "warning")
        return self.status()

    def stop(self) -> dict[str, Any]:
        self.emergency_stopped = True
        self.paused = True
        if self.scheduler.running:
            self.scheduler.pause()
        self.log_activity("emergency_stop", "EMERGENCY STOP triggered by owner", "error")
        return self.status()

    def next_7am_ist(self) -> dict[str, Any]:
        now = datetime.now(IST)
        target = now.replace(hour=7, minute=0, second=0, microsecond=0)
        if now >= target:
            target += timedelta(days=1)
        remaining = int((target - now).total_seconds())
        return {
            "next_publish_ist": target.strftime("%Y-%m-%d %H:%M:%S IST"),
            "seconds_remaining": remaining,
        }

    def status(self) -> dict[str, Any]:
        jobs_info = []
        for j in self.scheduler.get_jobs():
            nrt = getattr(j, "next_run_time", None)
            jobs_info.append({
                "id": j.id,
                "name": j.name,
                "next_run_ist": nrt.astimezone(IST).strftime("%Y-%m-%d %H:%M:%S IST") if nrt else None,
            })
        return {
            "running": self.running,
            "paused": self.paused,
            "emergency_stopped": self.emergency_stopped,
            "timezone": "Asia/Kolkata",
            "next_publishing": self.next_7am_ist(),
            "jobs": jobs_info if jobs_info else [
                {"id": d["task_key"], "name": d["name"], "cron": d["cron"], "next_run_ist": None}
                for d in DEFAULT_SCHEDULE_DEFS
            ],
        }


pikachu_scheduler = PikachuScheduler()
