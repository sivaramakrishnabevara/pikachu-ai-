# PIKACHU AI — YouTube Shorts AI Automation Studio

**PIKACHU AI** is a local-first Windows desktop application (Electron + React + FastAPI + MySQL + FFmpeg + Ollama) built exclusively for **Telugu Kids 2D Cartoon YouTube Shorts** (`1080×1920`, `9:16`, `30 FPS`, `45s`, `H.264 + AAC`).

## Fixed Configuration
- **Platform**: YouTube Shorts only
- **Niche & Language**: Telugu Kids Entertainment & Education (`te-IN`, Made for Kids)
- **Video Spec**: `1080×1920` (9:16), `30 FPS`, `45s`, `MP4 (H.264 yuv420p + AAC 48kHz +faststart)`
- **Daily Schedule**: `7:00 AM Asia/Kolkata` (1 Short/day)
- **Database**: Local MySQL 8.0+ (`pikachu_ai`, `utf8mb4`)
- **Security**: Localhost-bound backend, Electron `contextIsolation: true` / `nodeIntegration: false`, Windows DPAPI token protection, explicit owner approval before publishing.

## Quick Start
1. Run `scripts\setup.bat`
2. Initialize MySQL database using `database\schema.sql` and `database\seed.sql` (compatible with DBeaver)
3. Set `MYSQL_PASSWORD`, `YOUTUBE_CLIENT_ID`, and `YOUTUBE_CLIENT_SECRET` in `backend\.env`
4. Run `scripts\start.bat`

## Documentation
- [Installation Guide](docs/INSTALLATION.md)
- [YouTube API Setup Guide](docs/API_SETUP.md)
- [User Guide](docs/USER_GUIDE.md)
- [Troubleshooting](docs/TROUBLESHOOTING.md)
- [Security](docs/SECURITY.md)
- [Asset & Dependency Licenses](docs/LICENSES.md)
