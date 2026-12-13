"""
PIKACHU AI — Windows Desktop Notifications (Section 34)
Deduplicates notifications by event_key so the same event is never spammed.
"""
from __future__ import annotations

import subprocess
from datetime import datetime, timezone
from typing import Any


_SENT_EVENT_KEYS: set[str] = set()
_NOTIFICATION_FEED: list[dict[str, Any]] = []


def send_desktop_notification(
    event_key: str,
    title: str,
    message: str,
    severity: str = "info",
    show_windows_toast: bool = True,
) -> dict[str, Any] | None:
    if event_key in _SENT_EVENT_KEYS:
        return None

    _SENT_EVENT_KEYS.add(event_key)
    record = {
        "event_key": event_key,
        "title": title,
        "message": message,
        "severity": severity,
        "is_read": False,
        "created_at": datetime.now(timezone.utc).isoformat(),
    }
    _NOTIFICATION_FEED.insert(0, record)
    if len(_NOTIFICATION_FEED) > 200:
        _NOTIFICATION_FEED.pop()

    if show_windows_toast:
        try:
            safe_title = title.replace("'", "''")
            safe_msg = message.replace("'", "''")
            ps_script = (
                f"[Windows.UI.Notifications.ToastNotificationManager, Windows.UI.Notifications, ContentType = WindowsRuntime] > $null; "
                f"$xml = [Windows.UI.Notifications.ToastNotificationManager]::GetTemplateContent([Windows.UI.Notifications.ToastTemplateType]::ToastText02); "
                f"$texts = $xml.GetElementsByTagName('text'); "
                f"$texts.Item(0).AppendChild($xml.CreateTextNode('{safe_title}')) > $null; "
                f"$texts.Item(1).AppendChild($xml.CreateTextNode('{safe_msg}')) > $null; "
                f"$toast = [Windows.UI.Notifications.ToastNotification]::new($xml); "
                f"[Windows.UI.Notifications.ToastNotificationManager]::CreateToastNotifier('PIKACHU AI').Show($toast)"
            )
            subprocess.Popen(
                ["powershell", "-NoProfile", "-WindowStyle", "Hidden", "-Command", ps_script],
                stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL,
            )
        except Exception:
            pass
    return record


def get_notifications() -> list[dict[str, Any]]:
    return list(_NOTIFICATION_FEED)
