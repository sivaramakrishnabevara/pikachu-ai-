"""
PIKACHU AI — SEO & Platform Metadata Generator (Section 16)
Generates distinct YouTube Shorts & Instagram Reels metadata tailored to the story,
with Made for Kids compliance and AI-content disclosure.
"""
from __future__ import annotations

from typing import Any

from app.schemas.studio import StoryJSONSchema

BASE_HASHTAGS = [
    "#TeluguKidsStories",
    "#TeluguCartoons",
    "#KidsStories",
    "#MoralStories",
    "#TeluguShorts",
    "#CartoonStories",
]


def generate_platform_metadata(story: StoryJSONSchema) -> dict[str, Any]:
    tags = list(dict.fromkeys(story.hashtags + BASE_HASHTAGS))[:12]
    yt_title = story.youtube_title[:100]
    yt_desc = (
        f"{story.youtube_description}\n\n"
        f"కథ పేరు: {story.title_telugu}\n"
        f"నీతి: {story.moral}\n\n"
        f"Language: Telugu (te-IN) | Audience: Kids & Families\n"
        f"Disclosure: Original 2D animated story created with AI-assisted tools.\n"
        + " ".join(tags[:6])
    )
    ig_caption = (
        f"{story.instagram_caption}\n\n"
        f"✨ నీతి: {story.moral}\n"
        f"🎨 AI-assisted original 2D cartoon for families.\n\n"
        + " ".join(tags[:8])
    )

    return {
        "youtube": {
            "title": yt_title,
            "description": yt_desc,
            "tags": [t.lstrip("#") for t in tags],
            "default_language": "te",
            "default_audio_language": "te",
            "self_declared_made_for_kids": True,
            "contains_synthetic_media": True,
            "comments_disabled": True,
        },
        "instagram": {
            "caption": ig_caption,
            "hashtags": tags,
            "alt_text": f"Original 2D cartoon story in Telugu: {story.title_english}",
            "ai_content_disclosure": True,
        },
    }
