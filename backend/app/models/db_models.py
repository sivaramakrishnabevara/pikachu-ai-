"""
PIKACHU AI — SQLAlchemy 2.0 ORM Models matching database/schema.sql
"""
from __future__ import annotations

from datetime import date, datetime, time
from typing import Any

from sqlalchemy import (
    JSON,
    BigInteger,
    Date,
    DateTime,
    Enum,
    Float,
    ForeignKey,
    Integer,
    Numeric,
    String,
    Text,
    Time,
    func,
)
from sqlalchemy.orm import Mapped, mapped_column

from app.database import Base


class AppSetting(Base):
    __tablename__ = "app_settings"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    setting_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    setting_value: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    description: Mapped[str | None] = mapped_column(String(512))
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class SocialAccount(Base):
    __tablename__ = "social_accounts"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    platform: Mapped[str] = mapped_column(Enum("youtube"), default="youtube", nullable=False)
    account_id: Mapped[str] = mapped_column(String(128), nullable=False)
    account_name: Mapped[str] = mapped_column(String(255), nullable=False)
    account_handle: Mapped[str | None] = mapped_column(String(255))
    account_type: Mapped[str | None] = mapped_column(String(64))
    linked_page_id: Mapped[str | None] = mapped_column(String(128))
    connection_status: Mapped[str] = mapped_column(
        Enum("connected", "disconnected", "expired", "error", "pending_review"), default="disconnected"
    )
    granted_scopes: Mapped[list[str] | None] = mapped_column(JSON)
    missing_requirements: Mapped[list[str] | None] = mapped_column(JSON)
    token_expires_at: Mapped[datetime | None] = mapped_column(DateTime(6))
    last_synced_at: Mapped[datetime | None] = mapped_column(DateTime(6))
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class ContentCategory(Base):
    __tablename__ = "content_categories"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    slug: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name_english: Mapped[str] = mapped_column(String(128), nullable=False)
    name_telugu: Mapped[str] = mapped_column(String(128), nullable=False)
    rotation_weekday: Mapped[int | None] = mapped_column(Integer)
    description: Mapped[str | None] = mapped_column(String(512))
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class Topic(Base):
    __tablename__ = "topics"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    topic_uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    category_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("content_categories.id"), nullable=False)
    title_telugu: Mapped[str] = mapped_column(String(255), nullable=False)
    title_english: Mapped[str] = mapped_column(String(255), nullable=False)
    concept_summary: Mapped[str] = mapped_column(Text, nullable=False)
    moral_theme: Mapped[str | None] = mapped_column(String(255))
    source: Mapped[str] = mapped_column(Enum("ai_auto", "manual", "analytics_suggested"), default="ai_auto")
    scheduled_weekday: Mapped[int | None] = mapped_column(Integer)
    status: Mapped[str] = mapped_column(Enum("proposed", "selected", "used", "rejected"), default="proposed")
    similarity_score: Mapped[float | None] = mapped_column(Float)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class Story(Base):
    __tablename__ = "stories"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    story_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    topic_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("topics.id"))
    category_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("content_categories.id"), nullable=False)
    title_telugu: Mapped[str] = mapped_column(String(255), nullable=False)
    title_english: Mapped[str] = mapped_column(String(255), nullable=False)
    language: Mapped[str] = mapped_column(String(16), default="te-IN")
    target_duration_seconds: Mapped[int] = mapped_column(Integer, default=45)
    story_text: Mapped[str] = mapped_column(Text, nullable=False)
    moral_text: Mapped[str] = mapped_column(String(512), nullable=False)
    youtube_title: Mapped[str] = mapped_column(String(150), nullable=False)
    youtube_description: Mapped[str] = mapped_column(Text, nullable=False)
    instagram_caption: Mapped[str] = mapped_column(Text, nullable=False)
    hashtags: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    made_for_kids: Mapped[int] = mapped_column(Integer, default=1)
    safety_status: Mapped[str] = mapped_column(Enum("pending", "passed", "failed", "needs_review"), default="pending")
    originality_score: Mapped[float | None] = mapped_column(Float)
    model_used: Mapped[str | None] = mapped_column(String(128))
    raw_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class Character(Base):
    __tablename__ = "characters"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    character_id: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    name: Mapped[str] = mapped_column(String(128), nullable=False)
    name_telugu: Mapped[str | None] = mapped_column(String(128))
    species: Mapped[str] = mapped_column(String(64), nullable=False)
    personality: Mapped[str] = mapped_column(String(255), nullable=False)
    color_palette: Mapped[dict[str, str]] = mapped_column(JSON, nullable=False)
    generation_seed: Mapped[int] = mapped_column(BigInteger, default=42)
    expressions: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    reference_image_path: Mapped[str | None] = mapped_column(String(512))
    license_info: Mapped[str] = mapped_column(String(255), default="Original PIKACHU AI Procedural SVG Asset (Owned)")
    is_active: Mapped[int] = mapped_column(Integer, default=1)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class Video(Base):
    __tablename__ = "videos"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    video_uuid: Mapped[str] = mapped_column(String(36), unique=True, nullable=False)
    story_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("stories.id"), nullable=False)
    title_telugu: Mapped[str] = mapped_column(String(255), nullable=False)
    title_english: Mapped[str] = mapped_column(String(255), nullable=False)
    file_path: Mapped[str | None] = mapped_column(String(512))
    file_size_bytes: Mapped[int] = mapped_column(BigInteger, default=0)
    file_hash_sha256: Mapped[str | None] = mapped_column(String(64))
    duration_seconds: Mapped[float] = mapped_column(Float, default=0.0)
    width: Mapped[int] = mapped_column(Integer, default=1080)
    height: Mapped[int] = mapped_column(Integer, default=1920)
    fps: Mapped[float] = mapped_column(Float, default=30.0)
    video_codec: Mapped[str] = mapped_column(String(32), default="h264")
    audio_codec: Mapped[str] = mapped_column(String(32), default="aac")
    status: Mapped[str] = mapped_column(String(32), default="PENDING")
    render_mode: Mapped[str] = mapped_column(Enum("cpu_procedural", "gpu_comfyui"), default="cpu_procedural")
    technical_valid: Mapped[int] = mapped_column(Integer, default=0)
    metadata_version: Mapped[int] = mapped_column(Integer, default=1)
    youtube_video_id: Mapped[str | None] = mapped_column(String(64))
    youtube_url: Mapped[str | None] = mapped_column(String(512))
    error_message: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class VideoApproval(Base):
    __tablename__ = "video_approvals"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    video_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("videos.id"), nullable=False)
    approved_by: Mapped[str] = mapped_column(String(64), default="owner")
    decision: Mapped[str] = mapped_column(Enum("approved", "rejected", "revoked"), nullable=False)
    file_hash_sha256: Mapped[str] = mapped_column(String(64), nullable=False)
    metadata_version: Mapped[int] = mapped_column(Integer, nullable=False)
    destinations: Mapped[list[str]] = mapped_column(JSON, nullable=False)
    scheduled_publish_ist: Mapped[datetime | None] = mapped_column(DateTime)
    notes: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class SafetyReport(Base):
    __tablename__ = "safety_reports"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    video_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("videos.id"), nullable=False)
    script_safety: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    visual_safety: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    audio_safety: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    educational_accuracy: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    originality_status: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    licensing_status: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    technical_validation: Mapped[str] = mapped_column(Enum("pass", "fail", "warning"), nullable=False)
    human_review_status: Mapped[str] = mapped_column(Enum("pending", "approved", "rejected"), default="pending")
    overall_passed: Mapped[int] = mapped_column(Integer, default=0)
    findings_json: Mapped[dict[str, Any]] = mapped_column(JSON, nullable=False)
    checked_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class PublishingJob(Base):
    __tablename__ = "publishing_jobs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    publish_key: Mapped[str] = mapped_column(String(191), unique=True, nullable=False)
    video_id: Mapped[int] = mapped_column(BigInteger, ForeignKey("videos.id"), nullable=False)
    social_account_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("social_accounts.id"))
    platform: Mapped[str] = mapped_column(Enum("youtube"), default="youtube", nullable=False)
    scheduled_at_utc: Mapped[datetime] = mapped_column(DateTime(6), nullable=False)
    status: Mapped[str] = mapped_column(String(32), default="scheduled")
    attempt_count: Mapped[int] = mapped_column(Integer, default=0)
    max_attempts: Mapped[int] = mapped_column(Integer, default=3)
    remote_container_id: Mapped[str | None] = mapped_column(String(128))
    remote_media_id: Mapped[str | None] = mapped_column(String(128))
    remote_url: Mapped[str | None] = mapped_column(String(512))
    last_error: Mapped[str | None] = mapped_column(Text)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class AnalyticsDaily(Base):
    __tablename__ = "analytics_daily"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    metric_date: Mapped[date] = mapped_column(Date, nullable=False)
    platform: Mapped[str] = mapped_column(Enum("youtube"), default="youtube", nullable=False)
    video_id: Mapped[int | None] = mapped_column(BigInteger, ForeignKey("videos.id"))
    views: Mapped[int | None] = mapped_column(BigInteger)
    reach: Mapped[int | None] = mapped_column(BigInteger)
    likes: Mapped[int | None] = mapped_column(BigInteger)
    comments_count: Mapped[int | None] = mapped_column(BigInteger)
    shares: Mapped[int | None] = mapped_column(BigInteger)
    saves: Mapped[int | None] = mapped_column(BigInteger)
    watch_time_seconds: Mapped[int | None] = mapped_column(BigInteger)
    avg_view_duration_seconds: Mapped[float | None] = mapped_column(Float)
    audience_retention_pct: Mapped[float | None] = mapped_column(Float)
    followers_or_subscribers_total: Mapped[int | None] = mapped_column(BigInteger)
    followers_or_subscribers_delta: Mapped[int | None] = mapped_column(Integer)
    raw_metrics_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    synced_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class AutomationTask(Base):
    __tablename__ = "automation_tasks"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    task_key: Mapped[str] = mapped_column(String(64), unique=True, nullable=False)
    task_name: Mapped[str] = mapped_column(String(128), nullable=False)
    cron_expression: Mapped[str] = mapped_column(String(64), nullable=False)
    timezone: Mapped[str] = mapped_column(String(64), default="Asia/Kolkata")
    is_enabled: Mapped[int] = mapped_column(Integer, default=1)
    last_run_at: Mapped[datetime | None] = mapped_column(DateTime(6))
    next_run_at: Mapped[datetime | None] = mapped_column(DateTime(6))
    last_status: Mapped[str | None] = mapped_column(String(32))
    updated_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now(), onupdate=func.now())


class Notification(Base):
    __tablename__ = "notifications"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    event_key: Mapped[str] = mapped_column(String(128), unique=True, nullable=False)
    title: Mapped[str] = mapped_column(String(255), nullable=False)
    message: Mapped[str] = mapped_column(Text, nullable=False)
    severity: Mapped[str] = mapped_column(Enum("info", "success", "warning", "error"), default="info")
    is_read: Mapped[int] = mapped_column(Integer, default=0)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())


class AuditLog(Base):
    __tablename__ = "audit_logs"
    id: Mapped[int] = mapped_column(BigInteger, primary_key=True, autoincrement=True)
    actor: Mapped[str] = mapped_column(String(64), default="system")
    action: Mapped[str] = mapped_column(String(128), nullable=False)
    entity_type: Mapped[str | None] = mapped_column(String(64))
    entity_id: Mapped[str | None] = mapped_column(String(64))
    details_json: Mapped[dict[str, Any] | None] = mapped_column(JSON)
    created_at: Mapped[datetime] = mapped_column(DateTime(6), server_default=func.now())
