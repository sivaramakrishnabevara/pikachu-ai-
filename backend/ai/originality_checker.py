"""
PIKACHU AI — Originality Checker (Section 6 & 17)
Checks story similarity against previously stored stories to prevent repetitive or duplicate content.
"""
from __future__ import annotations

from difflib import SequenceMatcher
from typing import Any


def check_story_originality(
    title_english: str,
    story_text: str,
    existing_stories: list[dict[str, str]],
    threshold: float = 0.82,
) -> dict[str, Any]:
    max_title_sim = 0.0
    max_body_sim = 0.0
    matched_id = None

    for prev in existing_stories:
        t_sim = SequenceMatcher(None, title_english.lower().strip(), prev.get("title_english", "").lower().strip()).ratio()
        b_sim = SequenceMatcher(None, story_text.strip(), prev.get("story_text", "").strip()).ratio()
        if max(t_sim, b_sim) > max(max_title_sim, max_body_sim):
            max_title_sim = t_sim
            max_body_sim = b_sim
            matched_id = prev.get("story_id")

    passed = max_title_sim < threshold and max_body_sim < threshold
    return {
        "passed": passed,
        "max_title_similarity": round(max_title_sim, 3),
        "max_body_similarity": round(max_body_sim, 3),
        "closest_story_id": matched_id,
    }
