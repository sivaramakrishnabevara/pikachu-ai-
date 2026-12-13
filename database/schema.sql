-- PIKACHU AI — Local MySQL 8.0+ Database Schema
-- DBeaver-compatible, utf8mb4 for full Telugu Unicode & emoji support.
-- All timestamps stored in UTC; displayed in Asia/Kolkata in the UI.

CREATE DATABASE IF NOT EXISTS `pikachu_ai`
  CHARACTER SET utf8mb4
  COLLATE utf8mb4_unicode_ci;

USE `pikachu_ai`;

-- 1. Application Settings
CREATE TABLE IF NOT EXISTS `app_settings` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `setting_key` VARCHAR(128) NOT NULL,
  `setting_value` JSON NOT NULL,
  `description` VARCHAR(512) NULL,
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_app_settings_key` (`setting_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 2. Local Users (single/multi-owner local desktop auth)
CREATE TABLE IF NOT EXISTS `local_users` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `username` VARCHAR(64) NOT NULL,
  `display_name` VARCHAR(128) NOT NULL,
  `role` ENUM('owner', 'reviewer') NOT NULL DEFAULT 'owner',
  `api_token_hash` VARCHAR(255) NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `last_login_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_local_users_username` (`username`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 3. Social Accounts (YouTube & Instagram)
CREATE TABLE IF NOT EXISTS `social_accounts` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `platform` ENUM('youtube', 'instagram') NOT NULL,
  `account_id` VARCHAR(128) NOT NULL,
  `account_name` VARCHAR(255) NOT NULL,
  `account_handle` VARCHAR(255) NULL,
  `account_type` VARCHAR(64) NULL,
  `linked_page_id` VARCHAR(128) NULL,
  `connection_status` ENUM('connected', 'disconnected', 'expired', 'error', 'pending_review') NOT NULL DEFAULT 'disconnected',
  `granted_scopes` JSON NULL,
  `missing_requirements` JSON NULL,
  `token_expires_at` DATETIME(6) NULL,
  `last_synced_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_social_platform_account` (`platform`, `account_id`),
  KEY `idx_social_platform_status` (`platform`, `connection_status`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 4. Credential References (references DPAPI / Windows Credential Manager, never plaintext secrets)
CREATE TABLE IF NOT EXISTS `credential_references` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `social_account_id` BIGINT UNSIGNED NULL,
  `provider` VARCHAR(64) NOT NULL,
  `credential_target` VARCHAR(255) NOT NULL,
  `storage_backend` ENUM('windows_credential_manager', 'dpapi_file') NOT NULL DEFAULT 'dpapi_file',
  `key_fingerprint` VARCHAR(128) NULL,
  `expires_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_cred_target` (`credential_target`),
  KEY `idx_cred_social_account` (`social_account_id`),
  CONSTRAINT `fk_cred_social_account` FOREIGN KEY (`social_account_id`) REFERENCES `social_accounts` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 5. Content Categories & Weekly Rotation
CREATE TABLE IF NOT EXISTS `content_categories` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `slug` VARCHAR(64) NOT NULL,
  `name_english` VARCHAR(128) NOT NULL,
  `name_telugu` VARCHAR(128) NOT NULL,
  `rotation_weekday` TINYINT UNSIGNED NULL COMMENT '0=Mon .. 6=Sun',
  `description` VARCHAR(512) NULL,
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_category_slug` (`slug`),
  KEY `idx_category_weekday` (`rotation_weekday`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 6. Topics
CREATE TABLE IF NOT EXISTS `topics` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `topic_uuid` CHAR(36) NOT NULL,
  `category_id` BIGINT UNSIGNED NOT NULL,
  `title_telugu` VARCHAR(255) NOT NULL,
  `title_english` VARCHAR(255) NOT NULL,
  `concept_summary` TEXT NOT NULL,
  `moral_theme` VARCHAR(255) NULL,
  `source` ENUM('ai_auto', 'manual', 'analytics_suggested') NOT NULL DEFAULT 'ai_auto',
  `scheduled_weekday` TINYINT UNSIGNED NULL,
  `status` ENUM('proposed', 'selected', 'used', 'rejected') NOT NULL DEFAULT 'proposed',
  `similarity_score` FLOAT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_topic_uuid` (`topic_uuid`),
  KEY `idx_topics_category_status` (`category_id`, `status`),
  CONSTRAINT `fk_topics_category` FOREIGN KEY (`category_id`) REFERENCES `content_categories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 7. Stories
CREATE TABLE IF NOT EXISTS `stories` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `story_id` VARCHAR(64) NOT NULL,
  `topic_id` BIGINT UNSIGNED NULL,
  `category_id` BIGINT UNSIGNED NOT NULL,
  `title_telugu` VARCHAR(255) NOT NULL,
  `title_english` VARCHAR(255) NOT NULL,
  `language` VARCHAR(16) NOT NULL DEFAULT 'te-IN',
  `target_duration_seconds` INT UNSIGNED NOT NULL DEFAULT 45,
  `story_text` TEXT NOT NULL,
  `moral_text` VARCHAR(512) NOT NULL,
  `youtube_title` VARCHAR(150) NOT NULL,
  `youtube_description` TEXT NOT NULL,
  `instagram_caption` TEXT NOT NULL,
  `hashtags` JSON NOT NULL,
  `made_for_kids` TINYINT(1) NOT NULL DEFAULT 1,
  `safety_status` ENUM('pending', 'passed', 'failed', 'needs_review') NOT NULL DEFAULT 'pending',
  `originality_score` FLOAT NULL,
  `model_used` VARCHAR(128) NULL,
  `raw_json` JSON NOT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_story_id` (`story_id`),
  KEY `idx_stories_topic` (`topic_id`),
  KEY `idx_stories_category` (`category_id`),
  KEY `idx_stories_safety` (`safety_status`),
  CONSTRAINT `fk_stories_topic` FOREIGN KEY (`topic_id`) REFERENCES `topics` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_stories_category` FOREIGN KEY (`category_id`) REFERENCES `content_categories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 8. Characters
CREATE TABLE IF NOT EXISTS `characters` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `character_id` VARCHAR(64) NOT NULL,
  `name` VARCHAR(128) NOT NULL,
  `name_telugu` VARCHAR(128) NULL,
  `species` VARCHAR(64) NOT NULL,
  `personality` VARCHAR(255) NOT NULL,
  `color_palette` JSON NOT NULL,
  `generation_seed` BIGINT NOT NULL DEFAULT 42,
  `expressions` JSON NOT NULL,
  `reference_image_path` VARCHAR(512) NULL,
  `license_info` VARCHAR(255) NOT NULL DEFAULT 'Original PIKACHU AI Procedural SVG Asset (CC0 / Owned)',
  `is_active` TINYINT(1) NOT NULL DEFAULT 1,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_character_id` (`character_id`),
  KEY `idx_characters_species` (`species`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 9. Character Assets (layered SVG parts & poses)
CREATE TABLE IF NOT EXISTS `character_assets` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `character_id` BIGINT UNSIGNED NOT NULL,
  `asset_type` ENUM('sheet', 'head', 'body', 'eyes', 'mouth', 'arm', 'leg', 'expression_pose') NOT NULL,
  `expression_name` VARCHAR(64) NOT NULL DEFAULT 'neutral',
  `file_path` VARCHAR(512) NOT NULL,
  `mime_type` VARCHAR(64) NOT NULL DEFAULT 'image/svg+xml',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_char_assets_char` (`character_id`),
  CONSTRAINT `fk_char_assets_char` FOREIGN KEY (`character_id`) REFERENCES `characters` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 10. Storyboards
CREATE TABLE IF NOT EXISTS `storyboards` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `storyboard_uuid` CHAR(36) NOT NULL,
  `story_id` BIGINT UNSIGNED NOT NULL,
  `total_duration_seconds` INT UNSIGNED NOT NULL DEFAULT 45,
  `scene_count` INT UNSIGNED NOT NULL DEFAULT 7,
  `status` ENUM('draft', 'ready', 'locked') NOT NULL DEFAULT 'draft',
  `storyboard_json` JSON NOT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_storyboard_uuid` (`storyboard_uuid`),
  KEY `idx_storyboards_story` (`story_id`),
  CONSTRAINT `fk_storyboards_story` FOREIGN KEY (`story_id`) REFERENCES `stories` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 11. Scenes
CREATE TABLE IF NOT EXISTS `scenes` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `storyboard_id` BIGINT UNSIGNED NOT NULL,
  `scene_number` INT UNSIGNED NOT NULL,
  `start_time` FLOAT NOT NULL,
  `end_time` FLOAT NOT NULL,
  `narration_telugu` TEXT NOT NULL,
  `subtitle_text` TEXT NOT NULL,
  `character_names` JSON NOT NULL,
  `background_description` VARCHAR(512) NOT NULL,
  `background_style` VARCHAR(64) NOT NULL DEFAULT 'meadow',
  `character_actions` JSON NOT NULL,
  `facial_expressions` JSON NOT NULL,
  `camera_movement` VARCHAR(64) NOT NULL DEFAULT 'static',
  `sound_effects` JSON NOT NULL,
  `animation_instructions` JSON NOT NULL,
  `rendered_clip_path` VARCHAR(512) NULL,
  `audio_clip_path` VARCHAR(512) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_storyboard_scene_num` (`storyboard_id`, `scene_number`),
  CONSTRAINT `fk_scenes_storyboard` FOREIGN KEY (`storyboard_id`) REFERENCES `storyboards` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 12. Asset Licenses
CREATE TABLE IF NOT EXISTS `asset_licenses` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `asset_name` VARCHAR(255) NOT NULL,
  `asset_category` ENUM('music', 'sfx', 'font', 'character', 'background', 'voice', 'model') NOT NULL,
  `file_path` VARCHAR(512) NOT NULL,
  `license_type` VARCHAR(128) NOT NULL,
  `commercial_use_allowed` TINYINT(1) NOT NULL DEFAULT 1,
  `attribution_required` TINYINT(1) NOT NULL DEFAULT 0,
  `attribution_text` VARCHAR(512) NULL,
  `source_url` VARCHAR(512) NULL,
  `verified_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_licenses_category` (`asset_category`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 13. Audio Assets (TTS narration, BGM, SFX)
CREATE TABLE IF NOT EXISTS `audio_assets` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `story_id` BIGINT UNSIGNED NULL,
  `scene_number` INT UNSIGNED NULL,
  `audio_type` ENUM('narration', 'bgm', 'sfx', 'mixed') NOT NULL,
  `provider` VARCHAR(64) NOT NULL,
  `voice_name` VARCHAR(128) NULL,
  `file_path` VARCHAR(512) NOT NULL,
  `duration_seconds` FLOAT NOT NULL DEFAULT 0,
  `sample_rate` INT UNSIGNED NOT NULL DEFAULT 48000,
  `license_id` BIGINT UNSIGNED NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_audio_story` (`story_id`),
  KEY `idx_audio_license` (`license_id`),
  CONSTRAINT `fk_audio_story` FOREIGN KEY (`story_id`) REFERENCES `stories` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_audio_license` FOREIGN KEY (`license_id`) REFERENCES `asset_licenses` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 14. Subtitles
CREATE TABLE IF NOT EXISTS `subtitles` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `story_id` BIGINT UNSIGNED NOT NULL,
  `language` VARCHAR(16) NOT NULL DEFAULT 'te-IN',
  `srt_path` VARCHAR(512) NULL,
  `ass_path` VARCHAR(512) NULL,
  `font_name` VARCHAR(128) NOT NULL DEFAULT 'Nirmala UI',
  `font_size` INT UNSIGNED NOT NULL DEFAULT 46,
  `cues_json` JSON NOT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_subtitles_story` (`story_id`),
  CONSTRAINT `fk_subtitles_story` FOREIGN KEY (`story_id`) REFERENCES `stories` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 15. Videos
CREATE TABLE IF NOT EXISTS `videos` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `video_uuid` CHAR(36) NOT NULL,
  `story_id` BIGINT UNSIGNED NOT NULL,
  `title_telugu` VARCHAR(255) NOT NULL,
  `title_english` VARCHAR(255) NOT NULL,
  `file_path` VARCHAR(512) NULL,
  `file_size_bytes` BIGINT UNSIGNED NOT NULL DEFAULT 0,
  `file_hash_sha256` CHAR(64) NULL,
  `duration_seconds` FLOAT NOT NULL DEFAULT 0,
  `width` INT UNSIGNED NOT NULL DEFAULT 1080,
  `height` INT UNSIGNED NOT NULL DEFAULT 1920,
  `fps` FLOAT NOT NULL DEFAULT 30,
  `video_codec` VARCHAR(32) NOT NULL DEFAULT 'h264',
  `audio_codec` VARCHAR(32) NOT NULL DEFAULT 'aac',
  `status` ENUM(
    'PENDING', 'GENERATING_SCRIPT', 'GENERATING_ASSETS', 'GENERATING_VOICE',
    'GENERATING_ANIMATION', 'RENDERING', 'VALIDATING', 'SAFETY_REVIEW',
    'WAITING_APPROVAL', 'APPROVED', 'SCHEDULED', 'UPLOADING', 'PROCESSING',
    'PUBLISHED', 'FAILED', 'REJECTED', 'CANCELLED', 'MISSED'
  ) NOT NULL DEFAULT 'PENDING',
  `render_mode` ENUM('cpu_procedural', 'gpu_comfyui') NOT NULL DEFAULT 'cpu_procedural',
  `technical_valid` TINYINT(1) NOT NULL DEFAULT 0,
  `metadata_version` INT UNSIGNED NOT NULL DEFAULT 1,
  `youtube_video_id` VARCHAR(64) NULL,
  `youtube_url` VARCHAR(512) NULL,
  `instagram_media_id` VARCHAR(64) NULL,
  `instagram_permalink` VARCHAR(512) NULL,
  `error_message` TEXT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_video_uuid` (`video_uuid`),
  KEY `idx_videos_story` (`story_id`),
  KEY `idx_videos_status` (`status`),
  CONSTRAINT `fk_videos_story` FOREIGN KEY (`story_id`) REFERENCES `stories` (`id`) ON DELETE RESTRICT
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 16. Video Versions
CREATE TABLE IF NOT EXISTS `video_versions` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `video_id` BIGINT UNSIGNED NOT NULL,
  `version_number` INT UNSIGNED NOT NULL,
  `file_path` VARCHAR(512) NOT NULL,
  `file_hash_sha256` CHAR(64) NOT NULL,
  `metadata_version` INT UNSIGNED NOT NULL,
  `notes` VARCHAR(512) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_video_version` (`video_id`, `version_number`),
  CONSTRAINT `fk_video_versions_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 17. Thumbnails
CREATE TABLE IF NOT EXISTS `thumbnails` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `video_id` BIGINT UNSIGNED NOT NULL,
  `file_path` VARCHAR(512) NOT NULL,
  `width` INT UNSIGNED NOT NULL DEFAULT 1080,
  `height` INT UNSIGNED NOT NULL DEFAULT 1920,
  `format` ENUM('png', 'jpg') NOT NULL DEFAULT 'png',
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_thumbnails_video` (`video_id`),
  CONSTRAINT `fk_thumbnails_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 18. Safety Reports
CREATE TABLE IF NOT EXISTS `safety_reports` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `video_id` BIGINT UNSIGNED NOT NULL,
  `script_safety` ENUM('pass', 'fail', 'warning') NOT NULL,
  `visual_safety` ENUM('pass', 'fail', 'warning') NOT NULL,
  `audio_safety` ENUM('pass', 'fail', 'warning') NOT NULL,
  `educational_accuracy` ENUM('pass', 'fail', 'warning') NOT NULL,
  `originality_status` ENUM('pass', 'fail', 'warning') NOT NULL,
  `licensing_status` ENUM('pass', 'fail', 'warning') NOT NULL,
  `technical_validation` ENUM('pass', 'fail', 'warning') NOT NULL,
  `human_review_status` ENUM('pending', 'approved', 'rejected') NOT NULL DEFAULT 'pending',
  `overall_passed` TINYINT(1) NOT NULL DEFAULT 0,
  `findings_json` JSON NOT NULL,
  `checked_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_safety_video` (`video_id`),
  CONSTRAINT `fk_safety_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 19. Video Approvals
CREATE TABLE IF NOT EXISTS `video_approvals` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `video_id` BIGINT UNSIGNED NOT NULL,
  `approved_by` VARCHAR(64) NOT NULL DEFAULT 'owner',
  `decision` ENUM('approved', 'rejected', 'revoked') NOT NULL,
  `file_hash_sha256` CHAR(64) NOT NULL,
  `metadata_version` INT UNSIGNED NOT NULL,
  `destinations` JSON NOT NULL,
  `scheduled_publish_ist` DATETIME NULL,
  `notes` TEXT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_approvals_video` (`video_id`),
  CONSTRAINT `fk_approvals_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 20. Content Calendar
CREATE TABLE IF NOT EXISTS `content_calendar` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `calendar_date` DATE NOT NULL,
  `slot_time_ist` TIME NOT NULL DEFAULT '07:00:00',
  `category_id` BIGINT UNSIGNED NULL,
  `video_id` BIGINT UNSIGNED NULL,
  `status` ENUM('planned', 'generating', 'waiting_approval', 'scheduled', 'published', 'skipped', 'missed') NOT NULL DEFAULT 'planned',
  `notes` VARCHAR(512) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_calendar_date_slot` (`calendar_date`, `slot_time_ist`),
  KEY `idx_calendar_video` (`video_id`),
  CONSTRAINT `fk_calendar_category` FOREIGN KEY (`category_id`) REFERENCES `content_categories` (`id`) ON DELETE SET NULL,
  CONSTRAINT `fk_calendar_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 21. Publishing Jobs (idempotent daily publishing key)
CREATE TABLE IF NOT EXISTS `publishing_jobs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `publish_key` VARCHAR(191) NOT NULL COMMENT 'platform:account_id:YYYY-MM-DD:video_id',
  `video_id` BIGINT UNSIGNED NOT NULL,
  `social_account_id` BIGINT UNSIGNED NULL,
  `platform` ENUM('youtube', 'instagram') NOT NULL,
  `scheduled_at_utc` DATETIME(6) NOT NULL,
  `status` ENUM('scheduled', 'uploading', 'processing', 'published', 'failed', 'cancelled', 'missed') NOT NULL DEFAULT 'scheduled',
  `attempt_count` INT UNSIGNED NOT NULL DEFAULT 0,
  `max_attempts` INT UNSIGNED NOT NULL DEFAULT 3,
  `remote_container_id` VARCHAR(128) NULL,
  `remote_media_id` VARCHAR(128) NULL,
  `remote_url` VARCHAR(512) NULL,
  `last_error` TEXT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_publish_key` (`publish_key`),
  KEY `idx_pubjobs_status_sched` (`status`, `scheduled_at_utc`),
  KEY `idx_pubjobs_video` (`video_id`),
  CONSTRAINT `fk_pubjobs_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_pubjobs_account` FOREIGN KEY (`social_account_id`) REFERENCES `social_accounts` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 22. Publishing History
CREATE TABLE IF NOT EXISTS `publishing_history` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `publishing_job_id` BIGINT UNSIGNED NOT NULL,
  `video_id` BIGINT UNSIGNED NOT NULL,
  `platform` ENUM('youtube', 'instagram') NOT NULL,
  `action` VARCHAR(64) NOT NULL,
  `status` VARCHAR(64) NOT NULL,
  `remote_id` VARCHAR(128) NULL,
  `details_json` JSON NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_pubhist_job` (`publishing_job_id`),
  KEY `idx_pubhist_video` (`video_id`),
  CONSTRAINT `fk_pubhist_job` FOREIGN KEY (`publishing_job_id`) REFERENCES `publishing_jobs` (`id`) ON DELETE CASCADE,
  CONSTRAINT `fk_pubhist_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 23. Platform Comments (Instagram comments)
CREATE TABLE IF NOT EXISTS `platform_comments` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `platform` ENUM('instagram', 'youtube') NOT NULL DEFAULT 'instagram',
  `remote_comment_id` VARCHAR(128) NOT NULL,
  `remote_media_id` VARCHAR(128) NOT NULL,
  `video_id` BIGINT UNSIGNED NULL,
  `author_username` VARCHAR(128) NOT NULL,
  `comment_text` TEXT NOT NULL,
  `classification` ENUM(
    'positive_feedback', 'parent_feedback', 'story_request',
    'educational_question', 'general_question', 'spam',
    'abusive', 'suspicious', 'child_privacy_concern', 'unclassified'
  ) NOT NULL DEFAULT 'unclassified',
  `status` ENUM('unread', 'reply_suggested', 'approved', 'replied', 'ignored', 'flagged') NOT NULL DEFAULT 'unread',
  `comment_timestamp_utc` DATETIME(6) NOT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_platform_comment_id` (`platform`, `remote_comment_id`),
  KEY `idx_comments_status` (`status`),
  KEY `idx_comments_video` (`video_id`),
  CONSTRAINT `fk_comments_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 24. Comment Replies
CREATE TABLE IF NOT EXISTS `comment_replies` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `comment_id` BIGINT UNSIGNED NOT NULL,
  `suggested_reply` TEXT NOT NULL,
  `final_reply` TEXT NULL,
  `status` ENUM('draft', 'approved', 'published', 'failed', 'rejected') NOT NULL DEFAULT 'draft',
  `remote_reply_id` VARCHAR(128) NULL,
  `approved_by` VARCHAR(64) NULL,
  `published_at` DATETIME(6) NULL,
  `error_message` TEXT NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_replies_comment` (`comment_id`),
  CONSTRAINT `fk_replies_comment` FOREIGN KEY (`comment_id`) REFERENCES `platform_comments` (`id`) ON DELETE CASCADE
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 25. Analytics Daily (distinct per platform, never merged into misleading totals)
CREATE TABLE IF NOT EXISTS `analytics_daily` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `metric_date` DATE NOT NULL,
  `platform` ENUM('youtube', 'instagram') NOT NULL,
  `video_id` BIGINT UNSIGNED NULL,
  `views` BIGINT UNSIGNED NULL,
  `reach` BIGINT UNSIGNED NULL,
  `likes` BIGINT UNSIGNED NULL,
  `comments_count` BIGINT UNSIGNED NULL,
  `shares` BIGINT UNSIGNED NULL,
  `saves` BIGINT UNSIGNED NULL,
  `watch_time_seconds` BIGINT UNSIGNED NULL,
  `avg_view_duration_seconds` FLOAT NULL,
  `audience_retention_pct` FLOAT NULL,
  `followers_or_subscribers_total` BIGINT UNSIGNED NULL,
  `followers_or_subscribers_delta` INT NULL,
  `raw_metrics_json` JSON NULL,
  `synced_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_analytics_date_plat_vid` (`metric_date`, `platform`, `video_id`),
  KEY `idx_analytics_plat_date` (`platform`, `metric_date`),
  CONSTRAINT `fk_analytics_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 26. Revenue Records
CREATE TABLE IF NOT EXISTS `revenue_records` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `record_date` DATE NOT NULL,
  `platform` ENUM('youtube', 'instagram') NOT NULL,
  `estimated_revenue_usd` DECIMAL(12, 4) NULL,
  `currency` VARCHAR(8) NOT NULL DEFAULT 'USD',
  `monetization_status` VARCHAR(64) NOT NULL DEFAULT 'unavailable',
  `source` ENUM('youtube_analytics_api', 'manual', 'unavailable') NOT NULL DEFAULT 'unavailable',
  `notes` VARCHAR(512) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_revenue_date_platform` (`record_date`, `platform`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 27. Automation Tasks
CREATE TABLE IF NOT EXISTS `automation_tasks` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `task_key` VARCHAR(64) NOT NULL,
  `task_name` VARCHAR(128) NOT NULL,
  `cron_expression` VARCHAR(64) NOT NULL,
  `timezone` VARCHAR(64) NOT NULL DEFAULT 'Asia/Kolkata',
  `is_enabled` TINYINT(1) NOT NULL DEFAULT 1,
  `last_run_at` DATETIME(6) NULL,
  `next_run_at` DATETIME(6) NULL,
  `last_status` VARCHAR(32) NULL,
  `updated_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6) ON UPDATE CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_task_key` (`task_key`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 28. Job Executions
CREATE TABLE IF NOT EXISTS `job_executions` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `job_uuid` CHAR(36) NOT NULL,
  `job_type` VARCHAR(64) NOT NULL,
  `video_id` BIGINT UNSIGNED NULL,
  `status` VARCHAR(32) NOT NULL DEFAULT 'PENDING',
  `progress_pct` TINYINT UNSIGNED NOT NULL DEFAULT 0,
  `current_step` VARCHAR(128) NULL,
  `error_message` TEXT NULL,
  `started_at` DATETIME(6) NULL,
  `finished_at` DATETIME(6) NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_job_uuid` (`job_uuid`),
  KEY `idx_job_exec_status` (`status`),
  KEY `idx_job_exec_video` (`video_id`),
  CONSTRAINT `fk_job_exec_video` FOREIGN KEY (`video_id`) REFERENCES `videos` (`id`) ON DELETE SET NULL
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 29. Notifications
CREATE TABLE IF NOT EXISTS `notifications` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `event_key` VARCHAR(128) NOT NULL,
  `title` VARCHAR(255) NOT NULL,
  `message` TEXT NOT NULL,
  `severity` ENUM('info', 'success', 'warning', 'error') NOT NULL DEFAULT 'info',
  `is_read` TINYINT(1) NOT NULL DEFAULT 0,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  UNIQUE KEY `uq_notification_event_key` (`event_key`),
  KEY `idx_notifications_read` (`is_read`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 30. Audit Logs
CREATE TABLE IF NOT EXISTS `audit_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `actor` VARCHAR(64) NOT NULL DEFAULT 'system',
  `action` VARCHAR(128) NOT NULL,
  `entity_type` VARCHAR(64) NULL,
  `entity_id` VARCHAR(64) NULL,
  `details_json` JSON NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_audit_created` (`created_at`),
  KEY `idx_audit_action` (`action`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;

-- 31. Error Logs
CREATE TABLE IF NOT EXISTS `error_logs` (
  `id` BIGINT UNSIGNED NOT NULL AUTO_INCREMENT,
  `module` VARCHAR(128) NOT NULL,
  `error_code` VARCHAR(64) NULL,
  `message` TEXT NOT NULL,
  `traceback` TEXT NULL,
  `context_json` JSON NULL,
  `created_at` DATETIME(6) NOT NULL DEFAULT CURRENT_TIMESTAMP(6),
  PRIMARY KEY (`id`),
  KEY `idx_error_module_created` (`module`, `created_at`)
) ENGINE=InnoDB DEFAULT CHARSET=utf8mb4 COLLATE=utf8mb4_unicode_ci;
