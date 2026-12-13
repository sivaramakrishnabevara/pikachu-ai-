"""
PIKACHU AI — Automatic Video Renderer & Audio Mixer (Section 13 & 14)
- Synthesizes original CC0-owned happy instrumental background music (zero copyright risk)
- Automatic audio ducking (reduces BGM during Telugu narration)
- Combines 7 animated scenes + Telugu narration + ducked BGM + burned-in Telugu subtitles
- Outputs 1080x1920, 45s, 30 FPS, H.264 (yuv420p), AAC 48kHz, +faststart MP4
- Verifies output via FFprobe and computes SHA-256 hash
"""
from __future__ import annotations

import json
import math
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

from app.config import STORAGE_DIR, get_settings
from app.utils.security import compute_sha256


def ensure_original_bgm(bgm_name: str = "happy_kids_ukulele_synth.wav", duration_sec: float = 46.0) -> Path:
    """Synthesize a cheerful, gentle, original CC0 instrumental melody locally."""
    bgm_dir = STORAGE_DIR / "music"
    bgm_dir.mkdir(parents=True, exist_ok=True)
    bgm_path = bgm_dir / bgm_name
    if bgm_path.exists() and bgm_path.stat().st_size > 10000:
        return bgm_path

    sample_rate = 48000
    n_samples = int(sample_rate * duration_sec)
    notes = [261.63, 329.63, 392.00, 523.25, 392.00, 329.63, 293.66, 349.23]  # C major cheerful arpeggio
    beat_dur = 0.375

    with wave.open(str(bgm_path), "wb") as wf:
        wf.setnchannels(2)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            beat_idx = int(t / beat_dur) % len(notes)
            local_t = t % beat_dur
            freq = notes[beat_idx]
            env = math.exp(-4.5 * local_t) * 0.22
            # Soft sine + warm harmonic
            val = env * (0.75 * math.sin(2 * math.pi * freq * t) + 0.25 * math.sin(2 * math.pi * (freq * 0.5) * t))
            sample_int = int(32767 * max(-0.9, min(0.9, val)))
            frames.extend(struct.pack("<hh", sample_int, sample_int))
        wf.writeframes(bytes(frames))
    return bgm_path


def probe_video_file(video_path: Path) -> dict[str, Any]:
    """Verify final MP4 technical compliance with FFprobe."""
    settings = get_settings()
    res = subprocess.run(
        [
            settings.ffprobe_path, "-v", "quiet",
            "-print_format", "json", "-show_format", "-show_streams",
            str(video_path),
        ],
        capture_output=True, text=True, timeout=15,
    )
    if res.returncode != 0:
        return {"valid": False, "error": res.stderr}

    data = json.loads(res.stdout)
    streams = data.get("streams", [])
    v_stream = next((s for s in streams if s.get("codec_type") == "video"), None)
    a_stream = next((s for s in streams if s.get("codec_type") == "audio"), None)
    fmt = data.get("format", {})

    if not v_stream or not a_stream:
        return {"valid": False, "error": "Missing video or audio stream"}

    width = int(v_stream.get("width", 0))
    height = int(v_stream.get("height", 0))
    v_codec = v_stream.get("codec_name", "")
    pix_fmt = v_stream.get("pix_fmt", "")
    a_codec = a_stream.get("codec_name", "")
    sample_rate = int(a_stream.get("sample_rate", 0))
    duration = float(fmt.get("duration", 0.0))

    valid = (
        width == 1080
        and height == 1920
        and v_codec == "h264"
        and pix_fmt == "yuv420p"
        and a_codec == "aac"
        and sample_rate == 48000
        and 43.0 <= duration <= 46.5
    )

    return {
        "valid": valid,
        "width": width,
        "height": height,
        "video_codec": v_codec,
        "pix_fmt": pix_fmt,
        "audio_codec": a_codec,
        "audio_sample_rate": sample_rate,
        "duration_seconds": round(duration, 2),
        "file_size_bytes": video_path.stat().st_size,
    }


def render_final_video(
    story_id: str,
    scene_clips: list[str],
    narration_wav: str,
    ass_subtitle_path: str,
    bgm_path: str | None = None,
) -> dict[str, Any]:
    """
    Concatenate animated scenes, mix narration + ducked BGM, burn in Telugu ASS subtitles,
    and encode 45s 1080x1920 H.264 + AAC MP4 with +faststart.
    """
    settings = get_settings()
    temp_dir = STORAGE_DIR / "temporary" / story_id
    temp_dir.mkdir(parents=True, exist_ok=True)
    out_dir = STORAGE_DIR / "generated_videos"
    out_dir.mkdir(parents=True, exist_ok=True)

    concat_txt = temp_dir / "video_concat.txt"
    concat_txt.write_text(
        "\n".join([f"file '{Path(c).as_posix()}'" for c in scene_clips]),
        encoding="utf-8",
    )

    silent_concat_mp4 = temp_dir / "concat_silent.mp4"
    res1 = subprocess.run(
        [
            settings.ffmpeg_path, "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_txt), "-c:v", "copy", "-t", "45.0", str(silent_concat_mp4),
        ],
        capture_output=True, text=True, timeout=60,
    )
    if res1.returncode != 0:
        raise RuntimeError(f"FFmpeg video concat failed: {res1.stderr[-300:]}")

    bgm_file = Path(bgm_path) if bgm_path else ensure_original_bgm()
    mixed_audio_m4a = temp_dir / "mixed_audio.m4a"

    # Audio ducking via sidechaincompress + loudnorm
    res2 = subprocess.run(
        [
            settings.ffmpeg_path, "-y",
            "-i", str(narration_wav),
            "-i", str(bgm_file),
            "-filter_complex",
            "[1:a]volume=0.22[bgm];[bgm][0:a]sidechaincompress=threshold=0.03:ratio=6:attack=50:release=400[ducked];[0:a][ducked]amix=inputs=2:duration=first:dropout_transition=2,alimiter=limit=0.95[outa]",
            "-map", "[outa]", "-t", "45.0",
            "-c:a", "aac", "-ar", "48000", "-b:a", "192k",
            str(mixed_audio_m4a),
        ],
        capture_output=True, text=True, timeout=60,
    )
    if res2.returncode != 0:
        raise RuntimeError(f"FFmpeg audio mix failed: {res2.stderr[-300:]}")

    final_mp4 = out_dir / f"{story_id}_45s.mp4"
    # Escape Windows colon/backslashes for FFmpeg ass filter
    ass_escaped = Path(ass_subtitle_path).as_posix().replace(":", "\\:")

    res3 = subprocess.run(
        [
            settings.ffmpeg_path, "-y",
            "-i", str(silent_concat_mp4),
            "-i", str(mixed_audio_m4a),
            "-vf", f"ass='{ass_escaped}'",
            "-c:v", "libx264", "-pix_fmt", "yuv420p", "-r", "30",
            "-profile:v", "high", "-level", "4.1", "-crf", "20",
            "-c:a", "copy",
            "-movflags", "+faststart",
            "-t", "45.0",
            str(final_mp4),
        ],
        capture_output=True, text=True, timeout=120,
    )
    if res3.returncode != 0:
        raise RuntimeError(f"FFmpeg final render failed: {res3.stderr[-400:]}")

    probe = probe_video_file(final_mp4)
    file_hash = compute_sha256(final_mp4)

    return {
        "story_id": story_id,
        "file_path": str(final_mp4),
        "file_hash_sha256": file_hash,
        "probe": probe,
    }
