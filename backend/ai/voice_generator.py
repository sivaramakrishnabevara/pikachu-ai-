"""
PIKACHU AI — Telugu AI Voice Generation (Section 11)
Supports:
  1. edge-tts (te-IN-ShrutiNeural / te-IN-MohanNeural)
  2. Offline eSpeak NG (te) fallback
  3. Safe offline audio-bed fallback if neither TTS engine is available
Includes per-scene audio generation, FFprobe duration measurement, silence trimming, and loudnorm.
"""
from __future__ import annotations

import asyncio
import math
import shutil
import struct
import subprocess
import wave
from pathlib import Path
from typing import Any

from app.config import STORAGE_DIR, get_settings


def get_audio_duration(file_path: Path) -> float:
    settings = get_settings()
    try:
        res = subprocess.run(
            [
                settings.ffprobe_path, "-v", "error",
                "-show_entries", "format=duration",
                "-of", "default=noprint_wrappers=1:nokey=1",
                str(file_path),
            ],
            capture_output=True, text=True, timeout=10,
        )
        if res.returncode == 0 and res.stdout.strip():
            return float(res.stdout.strip())
    except Exception:
        pass
    return 0.0


def _write_gentle_narration_placeholder_wav(out_path: Path, duration_sec: float) -> Path:
    """Create a soft, pleasant chime+pause WAV when no TTS engine is reachable offline."""
    sample_rate = 48000
    n_samples = int(sample_rate * max(1.0, duration_sec))
    out_path.parent.mkdir(parents=True, exist_ok=True)
    with wave.open(str(out_path), "wb") as wf:
        wf.setnchannels(1)
        wf.setsampwidth(2)
        wf.setframerate(sample_rate)
        frames = bytearray()
        for i in range(n_samples):
            t = i / sample_rate
            env = math.exp(-3.0 * (t % 1.5)) * 0.12 if t < duration_sec - 0.2 else 0.0
            val = int(32767 * env * math.sin(2 * math.pi * 523.25 * t))
            frames.extend(struct.pack("<h", max(-32767, min(32767, val))))
        wf.writeframes(bytes(frames))
    return out_path


async def _edge_tts_synthesize(text: str, voice: str, out_mp3: Path, rate: str = "-5%") -> bool:
    try:
        import edge_tts
        communicate = edge_tts.Communicate(text=text, voice=voice, rate=rate)
        await communicate.save(str(out_mp3))
        return out_mp3.exists() and out_mp3.stat().st_size > 200
    except Exception:
        return False


def _gtts_synthesize(text: str, out_mp3: Path) -> bool:
    try:
        from gtts import gTTS
        tts = gTTS(text=text, lang="te", slow=False)
        tts.save(str(out_mp3))
        return out_mp3.exists() and out_mp3.stat().st_size > 200
    except Exception:
        return False


def _espeak_synthesize(text: str, out_wav: Path, espeak_path: str) -> bool:
    if not shutil.which(espeak_path):
        return False
    try:
        res = subprocess.run(
            [espeak_path, "-v", "te", "-s", "135", "-w", str(out_wav), text],
            capture_output=True, text=True, timeout=20,
        )
        return res.returncode == 0 and out_wav.exists() and out_wav.stat().st_size > 200
    except Exception:
        return False


def _normalize_and_fit_scene_audio(src_path: Path, dst_wav: Path, target_duration: float) -> Path:
    """Trim silence, normalize loudness, and pad/fit cleanly to scene slot without speeding up speech."""
    settings = get_settings()
    dst_wav.parent.mkdir(parents=True, exist_ok=True)
    cmd = [
        settings.ffmpeg_path, "-y", "-i", str(src_path),
        "-af", f"silenceremove=start_periods=1:start_threshold=-45dB,loudnorm=I=-16:TP=-1.5:LRA=11,apad=whole_dur={target_duration:.2f}",
        "-t", f"{target_duration:.2f}",
        "-ar", "48000", "-ac", "1",
        str(dst_wav),
    ]
    res = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if res.returncode != 0:
        raise RuntimeError(f"FFmpeg audio normalize failed: {res.stderr[-300:]}")
    return dst_wav


def generate_scene_voice(
    story_id: str,
    scene_number: int,
    narration_telugu: str,
    target_duration: float,
    gender: str | None = None,
) -> dict[str, Any]:
    settings = get_settings()
    voice_dir = STORAGE_DIR / "voices" / story_id
    voice_dir.mkdir(parents=True, exist_ok=True)

    chosen_gender = gender or settings.telugu_voice_gender
    edge_voice = "te-IN-ShrutiNeural" if chosen_gender == "female" else "te-IN-MohanNeural"

    raw_mp3 = voice_dir / f"scene_{scene_number:02d}_raw.mp3"
    raw_wav = voice_dir / f"scene_{scene_number:02d}_raw.wav"
    final_wav = voice_dir / f"scene_{scene_number:02d}.wav"

    provider_used = "fallback_chime"
    voice_name = "offline_chime"

    # 1. Try Edge TTS (unless forced to espeak_ng)
    if settings.tts_provider in ("auto", "edge_tts"):
        ok = asyncio.run(_edge_tts_synthesize(narration_telugu, edge_voice, raw_mp3))
        if ok:
            provider_used = "edge_tts"
            voice_name = edge_voice
            _normalize_and_fit_scene_audio(raw_mp3, final_wav, target_duration)
            return {
                "scene_number": scene_number,
                "provider": provider_used,
                "voice_name": voice_name,
                "file_path": str(final_wav),
                "duration_seconds": get_audio_duration(final_wav),
            }

    # 2. Try gTTS Telugu fallback
    if settings.tts_provider in ("auto", "edge_tts"):
        if _gtts_synthesize(narration_telugu, raw_mp3):
            provider_used = "gtts"
            voice_name = "te-gtts"
            _normalize_and_fit_scene_audio(raw_mp3, final_wav, target_duration)
            return {
                "scene_number": scene_number,
                "provider": provider_used,
                "voice_name": voice_name,
                "file_path": str(final_wav),
                "duration_seconds": get_audio_duration(final_wav),
            }

    # 3. Try eSpeak NG offline Telugu fallback
    if _espeak_synthesize(narration_telugu, raw_wav, settings.espeak_ng_path):
        provider_used = "espeak_ng"
        voice_name = "te"
        _normalize_and_fit_scene_audio(raw_wav, final_wav, target_duration)
        return {
            "scene_number": scene_number,
            "provider": provider_used,
            "voice_name": voice_name,
            "file_path": str(final_wav),
            "duration_seconds": get_audio_duration(final_wav),
        }

    # 3. Safe offline fallback so pipeline completes cleanly
    _write_gentle_narration_placeholder_wav(final_wav, target_duration)
    return {
        "scene_number": scene_number,
        "provider": provider_used,
        "voice_name": voice_name,
        "file_path": str(final_wav),
        "duration_seconds": get_audio_duration(final_wav),
    }


def generate_story_narration(story_id: str, scenes: list[dict[str, Any]], gender: str | None = None) -> dict[str, Any]:
    """Generate per-scene Telugu narration and concatenate into a 45s narration track."""
    settings = get_settings()
    voice_dir = STORAGE_DIR / "voices" / story_id
    voice_dir.mkdir(parents=True, exist_ok=True)

    scene_clips: list[dict[str, Any]] = []
    concat_list_path = voice_dir / "concat.txt"
    lines: list[str] = []

    for sc in scenes:
        dur = float(sc["end_time"]) - float(sc["start_time"])
        info = generate_scene_voice(
            story_id=story_id,
            scene_number=int(sc["scene_number"]),
            narration_telugu=sc["narration_telugu"],
            target_duration=dur,
            gender=gender,
        )
        scene_clips.append(info)
        p_str = Path(info["file_path"]).as_posix()
        lines.append(f"file '{p_str}'")

    concat_list_path.write_text("\n".join(lines), encoding="utf-8")
    full_wav = voice_dir / "full_narration.wav"
    res = subprocess.run(
        [
            settings.ffmpeg_path, "-y", "-f", "concat", "-safe", "0",
            "-i", str(concat_list_path), "-t", "45.0",
            "-ar", "48000", "-ac", "1", str(full_wav),
        ],
        capture_output=True, text=True, timeout=30,
    )
    if res.returncode != 0:
        raise RuntimeError(f"Failed to concatenate narration: {res.stderr[-300:]}")

    return {
        "story_id": story_id,
        "full_narration_path": str(full_wav),
        "duration_seconds": get_audio_duration(full_wav),
        "scene_clips": scene_clips,
        "provider": scene_clips[0]["provider"] if scene_clips else "unknown",
    }
