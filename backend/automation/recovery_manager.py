"""
PIKACHU AI — Crash & Missed-Schedule Recovery Manager (Section 19 & 33)
"""
from __future__ import annotations

from datetime import datetime, timezone
from typing import Any
import pytz

IST = pytz.timezone("Asia/Kolkata")


def evaluate_missed_schedule(
    scheduled_at_utc: datetime,
    now_utc: datetime | None = None,
    late_policy: str = "require_approval",
) -> dict[str, Any]:
    now = now_utc or datetime.now(timezone.utc)
    if scheduled_at_utc.tzinfo is None:
        scheduled_at_utc = scheduled_at_utc.replace(tzinfo=timezone.utc)

    if now <= scheduled_at_utc:
        return {"missed": False, "action": "on_schedule"}

    delay_minutes = round((now - scheduled_at_utc).total_seconds() / 60.0, 1)
    return {
        "missed": True,
        "delay_minutes": delay_minutes,
        "policy": late_policy,
        "action": "request_owner_approval" if late_policy == "require_approval" else late_policy,
        "alert_message": f"7:00 AM IST publishing deadline missed by {delay_minutes} minutes. Policy: {late_policy}.",
    }
