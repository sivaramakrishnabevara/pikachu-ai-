"""
PIKACHU AI — Pydantic Schemas for Story, Scene, Storyboard, Safety, Approval, Publishing, and Comments.
"""
from __future__ import annotations

from typing import Any, Literal
from pydantic import BaseModel, Field, field_validator


class SceneSchema(BaseModel):
    scene_number: int = Field(ge=1, le=20)
    start_time: float = Field(ge=0.0, lt=45.0)
    end_time: float = Field(gt=0.0, le=45.0)
    narration_telugu: str = Field(min_length=3)
    character_names: list[str] = Field(min_length=1)
    background_description: str = Field(min_length=3)
    background_style: str = "meadow"
    character_actions: dict[str, str] = Field(default_factory=dict)
    facial_expressions: dict[str, str] = Field(default_factory=dict)
    camera_movement: str = "gentle_pan"
    sound_effects: list[str] = Field(default_factory=list)
    subtitle_text: str = Field(min_length=2)
    animation_instructions: dict[str, Any] = Field(default_factory=dict)

    @field_validator("end_time")
    @classmethod
    def check_time_order(cls, v: float, info) -> float:
        start = info.data.get("start_time")
        if start is not None and v <= start:
            raise ValueError("end_time must be greater than start_time")
        return v


class StoryJSONSchema(BaseModel):
    """Exact required JSON schema from Section 7."""
    story_id: str = Field(min_length=3)
    title_telugu: str = Field(min_length=2)
    title_english: str = Field(min_length=2)
    category: str = Field(min_length=2)
    language: Literal["te-IN"] = "te-IN"
    target_duration_seconds: int = Field(default=45, ge=40, le=50)
    story: str = Field(min_length=20)
    moral: str = Field(min_length=5)
    characters: list[str] = Field(min_length=1)
    scenes: list[SceneSchema] = Field(min_length=5, max_length=10)
    youtube_title: str = Field(min_length=5, max_length=100)
    youtube_description: str = Field(min_length=10)
    instagram_caption: str = Field(min_length=10)
    hashtags: list[str] = Field(min_length=3)
    made_for_kids: bool = True
    safety_status: Literal["pending", "passed", "failed", "needs_review"] = "pending"


class TopicGenerateRequest(BaseModel):
    category: str | None = None
    weekday: int | None = Field(default=None, ge=0, le=6)
    manual_title_telugu: str | None = None
    manual_title_english: str | None = None
    manual_concept: str | None = None


class StoryGenerateRequest(BaseModel):
    topic_id: str | None = None
    category: str = "animal_stories"
    title_telugu: str | None = None
    title_english: str | None = None
    concept: str | None = None
    characters: list[str] | None = None


class CharacterGenerateRequest(BaseModel):
    name: str
    name_telugu: str
    species: Literal[
        "bunny", "baby_elephant", "little_monkey", "friendly_lion",
        "cute_puppy", "kitten", "little_turtle", "colorful_parrot", "magical_star_sprite"
    ]
    personality: str = "kind, curious, cheerful"
    primary_color: str = "#FFF5E4"
    secondary_color: str = "#FFB6C1"
    accent_color: str = "#FF6B6B"
    generation_seed: int = 42


class VideoApproveRequest(BaseModel):
    destinations: list[Literal["youtube"]] = Field(default=["youtube"], min_length=1)
    scheduled_publish_ist: str = Field(description="ISO datetime in Asia/Kolkata, e.g. 2026-12-14T07:00:00+05:30")
    notes: str | None = None


class VideoRejectRequest(BaseModel):
    reason: str = Field(min_length=3)


class PublishScheduleRequest(BaseModel):
    video_id: str
    platforms: list[Literal["youtube"]] = Field(default=["youtube"], min_length=1)
    scheduled_publish_ist: str
