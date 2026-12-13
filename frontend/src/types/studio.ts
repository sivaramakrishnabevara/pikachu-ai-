import { z } from 'zod';

export const VideoSchema = z.object({
  video_id: z.string(),
  story_id: z.string().optional(),
  title_telugu: z.string().default(''),
  title_english: z.string().default(''),
  category: z.string().default('animal_stories'),
  status: z.string(),
  progress_pct: z.number().default(0),
  current_step: z.string().default(''),
  file_path: z.string().nullable().optional(),
  file_size_bytes: z.number().optional(),
  duration_seconds: z.number().optional(),
  width: z.number().optional(),
  height: z.number().optional(),
  fps: z.number().optional(),
  technical_valid: z.boolean().optional(),
  safety_status: z.string().optional(),
  thumbnail_path: z.string().nullable().optional(),
  narration_provider: z.string().optional(),
  youtube_video_id: z.string().nullable().optional(),
  youtube_url: z.string().nullable().optional(),
  youtube_private_test_id: z.string().nullable().optional(),
  youtube_private_test_url: z.string().nullable().optional(),
  youtube_studio_url: z.string().nullable().optional(),
  youtube_privacy_status: z.string().nullable().optional(),
  youtube_processing_status: z.string().nullable().optional(),
  metadata: z.record(z.any()).optional(),
  created_at: z.string().optional(),
});

export type VideoItem = z.infer<typeof VideoSchema>;

export interface DashboardData {
  welcome: string;
  assistant_status: string;
  ist_datetime: string;
  next_publishing: {
    next_publish_ist: string;
    seconds_remaining: number;
  };
  todays_scheduled_video: VideoItem | null;
  latest_video_progress: VideoItem | null;
  latest_upload_progress: Record<string, unknown> | null;
  youtube_account: {
    connected: boolean;
    account_name?: string | null;
    account_id?: string | null;
    status: string;
  };
  counts: {
    total_subscribers: number;
    total_channel_views: number;
    total_videos: number;
    published_shorts: number;
    pending_approvals: number;
    scheduled_shorts: number;
  };
  hardware: {
    cpu_usage_pct: number;
    ram_usage_pct: number;
    ram_total_gb: number;
    gpu_available: boolean;
    gpu_name: string;
    disk_free_gb: number;
    profile: string;
  };
  automation: {
    running: boolean;
    paused: boolean;
    emergency_stopped: boolean;
    timezone: string;
    jobs: Array<{ id: string; name: string; cron?: string; next_run_ist?: string | null }>;
  };
  recent_activities: Array<{
    timestamp_ist: string;
    action: string;
    detail: string;
    status: string;
  }>;
}
