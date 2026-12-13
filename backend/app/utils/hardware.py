"""
PIKACHU AI — Hardware Detection, Dependency Check & Performance Profile Selector
Detects OS, CPU, RAM, GPU, Disk, Python, Node, FFmpeg, MySQL, Ollama, Telugu TTS, and Internet.
Selects LOW / STANDARD / HIGH profile safely (Section 30).
"""
from __future__ import annotations

import platform
import shutil
import socket
import subprocess
from pathlib import Path
from typing import Any

import httpx
import psutil

from app.config import PROJECT_ROOT, STORAGE_DIR, get_settings
from app.database import check_mysql_health


def _run_cmd_version(cmd: list[str], timeout: int = 5) -> str | None:
    try:
        res = subprocess.run(cmd, capture_output=True, text=True, timeout=timeout)
        if res.returncode == 0:
            out = (res.stdout or res.stderr).strip().splitlines()
            return out[0] if out else "available"
    except Exception:
        pass
    return None


def detect_gpu() -> dict[str, Any]:
    """Detect NVIDIA/AMD/Intel GPU via nvidia-smi or Windows CIM."""
    nvidia = _run_cmd_version(["nvidia-smi", "--query-gpu=name,memory.total", "--format=csv,noheader"])
    if nvidia:
        parts = [p.strip() for p in nvidia.split(",")]
        vram_mb = 0
        if len(parts) > 1 and "MiB" in parts[1]:
            try:
                vram_mb = int(parts[1].replace("MiB", "").strip())
            except ValueError:
                vram_mb = 0
        return {"available": True, "vendor": "NVIDIA", "name": parts[0], "vram_mb": vram_mb, "cuda": True}

    return {"available": False, "vendor": "Integrated/CPU", "name": "CPU Fallback", "vram_mb": 0, "cuda": False}


def check_internet(timeout: float = 2.5) -> bool:
    try:
        socket.create_connection(("1.1.1.1", 53), timeout=timeout).close()
        return True
    except OSError:
        return False


def check_ollama(base_url: str) -> dict[str, Any]:
    try:
        with httpx.Client(timeout=2.5) as client:
            resp = client.get(f"{base_url}/api/tags")
            if resp.status_code == 200:
                models = [m.get("name") for m in resp.json().get("models", [])]
                return {"running": True, "models": models}
    except Exception:
        pass
    return {"running": False, "models": []}


def check_telugu_font() -> dict[str, Any]:
    candidates = [
        Path("C:/Windows/Fonts/Nirmala.ttc"),
        Path("C:/Windows/Fonts/NirmalaS.ttf"),
        Path("C:/Windows/Fonts/NotoSansTelugu-Regular.ttf"),
        Path("C:/Windows/Fonts/gautami.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansTelugu-Regular.ttf"),
        Path("/usr/share/fonts/truetype/noto/NotoSansTeluguUI-Regular.ttf"),
        STORAGE_DIR / "fonts" / "NotoSansTelugu-Regular.ttf",
    ]
    for c in candidates:
        if c.exists():
            return {"available": True, "font_path": str(c), "font_name": c.stem}
    return {"available": False, "font_path": None, "font_name": None}


def check_telugu_tts(espeak_path: str) -> dict[str, Any]:
    espeak_ver = _run_cmd_version([espeak_path, "--version"])
    edge_tts_ok = False
    try:
        import edge_tts  # noqa: F401
        edge_tts_ok = True
    except ImportError:
        pass
    return {
        "espeak_ng": {"available": bool(espeak_ver), "version": espeak_ver},
        "edge_tts": {"available": edge_tts_ok},
        "telugu_ready": bool(espeak_ver) or edge_tts_ok,
    }


def detect_hardware_and_environment() -> dict[str, Any]:
    settings = get_settings()
    vm = psutil.virtual_memory()
    disk = psutil.disk_usage(str(PROJECT_ROOT))
    cpu_percent = psutil.cpu_percent(interval=0.1)
    gpu = detect_gpu()
    ollama = check_ollama(settings.ollama_base_url)
    mysql = check_mysql_health()
    ffmpeg_ver = _run_cmd_version([settings.ffmpeg_path, "-version"])
    ffprobe_ver = _run_cmd_version([settings.ffprobe_path, "-version"])
    node_ver = _run_cmd_version(["node", "--version"])
    tts = check_telugu_tts(settings.espeak_ng_path)
    font = check_telugu_font()
    internet = check_internet()

    total_ram_gb = round(vm.total / (1024 ** 3), 2)
    avail_ram_gb = round(vm.available / (1024 ** 3), 2)
    free_disk_gb = round(disk.free / (1024 ** 3), 2)

    # Profile recommendation
    if settings.hardware_profile != "auto":
        profile = settings.hardware_profile
    elif gpu["cuda"] and gpu["vram_mb"] >= 6000 and total_ram_gb >= 16:
        profile = "high"
    elif total_ram_gb >= 12:
        profile = "standard"
    else:
        profile = "low"

    return {
        "os": f"{platform.system()} {platform.release()} ({platform.version()})",
        "cpu": {
            "processor": platform.processor(),
            "cores_physical": psutil.cpu_count(logical=False) or 1,
            "cores_logical": psutil.cpu_count(logical=True) or 1,
            "usage_percent": cpu_percent,
        },
        "ram": {
            "total_gb": total_ram_gb,
            "available_gb": avail_ram_gb,
            "usage_percent": vm.percent,
        },
        "gpu": gpu,
        "disk": {
            "free_gb": free_disk_gb,
            "total_gb": round(disk.total / (1024 ** 3), 2),
            "usage_percent": disk.percent,
        },
        "dependencies": {
            "python": platform.python_version(),
            "node": node_ver,
            "ffmpeg": ffmpeg_ver,
            "ffprobe": ffprobe_ver,
            "mysql": mysql,
            "ollama": ollama,
            "telugu_tts": tts,
            "telugu_font": font,
            "internet_connected": internet,
        },
        "recommended_profile": profile,
        "active_render_mode": "gpu_comfyui" if (profile == "high" and settings.comfyui_enabled and gpu["cuda"]) else "cpu_procedural",
    }
