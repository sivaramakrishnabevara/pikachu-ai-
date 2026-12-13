"""
PIKACHU AI — Application Configuration
Loads settings from environment / .env with safe defaults for localhost Windows execution.
"""
from __future__ import annotations

import os
import secrets
from functools import lru_cache
from pathlib import Path
from typing import Literal

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict

# Project root: c:\Users\LENOVO\OneDrive\Desktop\pikachu
PROJECT_ROOT = Path(__file__).resolve().parents[2]
BACKEND_DIR = PROJECT_ROOT / "backend"
STORAGE_DIR = PROJECT_ROOT / "storage"
DATABASE_DIR = PROJECT_ROOT / "database"
MODELS_DIR = PROJECT_ROOT / "models"


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BACKEND_DIR / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    # Application
    app_name: str = "PIKACHU AI"
    app_env: str = "development"
    app_host: str = "127.0.0.1"
    app_port: int = 8765
    log_level: str = "INFO"
    timezone: str = "Asia/Kolkata"

    # Local / Cloud Auth & CORS
    local_api_secret: str = Field(default_factory=lambda: secrets.token_hex(32))
    frontend_url: str = ""
    cors_origins: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000,app://."
    auto_start_scheduler: bool = False

    # MySQL 8.0+
    mysql_host: str = "127.0.0.1"
    mysql_port: int = 3306
    mysql_user: str = "root"
    mysql_password: str = ""
    mysql_database: str = "pikachu_ai"

    # Ollama
    ollama_base_url: str = "http://127.0.0.1:11434"
    ollama_model: str = "qwen3:4b"
    ollama_fallback_model: str = "qwen3:1.7b"

    # Optional ComfyUI
    comfyui_enabled: bool = False
    comfyui_url: str = "http://127.0.0.1:8188"

    # Hardware Profile
    hardware_profile: Literal["auto", "low", "standard", "high"] = "auto"

    # TTS & Subtitles
    tts_provider: Literal["auto", "espeak_ng", "edge_tts", "piper"] = "auto"
    espeak_ng_path: str = "espeak-ng"
    telugu_voice_gender: Literal["female", "male"] = "female"

    # FFmpeg
    ffmpeg_path: str = "ffmpeg"
    ffprobe_path: str = "ffprobe"

    # Fixed Video Configuration (Section 2)
    video_width: int = 1080
    video_height: int = 1920
    video_fps: int = 30
    video_duration_seconds: int = 45
    video_codec: str = "libx264"
    audio_codec: str = "aac"
    audio_sample_rate: int = 48000

    # OAuth / Social APIs (YouTube Only)
    youtube_client_id: str = ""
    youtube_client_secret: str = ""
    youtube_redirect_uri: str = "http://127.0.0.1:8765/api/youtube/callback"

    # Scheduling
    daily_publish_hour: int = 7
    daily_publish_minute: int = 0
    late_publish_policy: Literal["require_approval", "auto_publish_next_slot", "skip"] = "require_approval"
    emergency_paused: bool = False

    @property
    def mysql_url(self) -> str:
        from urllib.parse import quote_plus
        pwd = quote_plus(self.mysql_password) if self.mysql_password else ""
        auth = f"{self.mysql_user}:{pwd}" if pwd else self.mysql_user
        return f"mysql+pymysql://{auth}@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}?charset=utf8mb4"

    @property
    def storage_paths(self) -> dict[str, Path]:
        subdirs = [
            "scripts", "storyboards", "characters", "backgrounds",
            "scenes", "animations", "voices", "music", "subtitles",
            "thumbnails", "generated_videos", "approved_videos",
            "published_videos", "temporary", "logs", "reports",
        ]
        return {name: STORAGE_DIR / name for name in subdirs}


@lru_cache(maxsize=1)
def get_settings() -> Settings:
    settings = Settings()
    for p in settings.storage_paths.values():
        p.mkdir(parents=True, exist_ok=True)
    return settings
