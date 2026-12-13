# PIKACHU AI — GitHub, Vercel & Persistent Linux Worker Deployment Guide

## Architecture
- **Frontend (Vercel)**: React + Vite dashboard (`frontend/`), accessible from mobile and laptop browsers.
- **Persistent Backend Worker (Linux VPS / Always-On Server)**: FastAPI + FFmpeg + Ollama + MySQL 8.0 + APScheduler (`docker-compose.yml`), handling 45s 1080×1920 rendering and 7:00 AM IST scheduling continuously.
- **Local Windows Desktop Mode**: Preserved intact via `scripts\start.bat` and `desktop/`.

> **Important**: Vercel serverless functions are **not** used for FFmpeg video rendering or cron scheduling. All video rendering, TTS, MySQL storage, and YouTube OAuth secrets remain exclusively on the backend.

---

## 1. Push to GitHub (Safe — Secrets Excluded)
`.gitignore` automatically excludes `backend/.env`, `storage/.credentials/`, `*.dpapi`, and generated media.
```bash
git init
git add .
git commit -m "PIKACHU AI YouTube Shorts Studio (Desktop + Vercel/Docker Cloud)"
git remote add origin https://github.com/<your-username>/pikachu-ai.git
git push -u origin main
```

---

## 2. Deploy Persistent Backend Worker (Linux Server with Docker Compose)
1. On your Linux server (e.g., Oracle Cloud Always Free ARM/AMD VM, Hetzner, or Ubuntu VPS):
   ```bash
   git clone https://github.com/<your-username>/pikachu-ai.git
   cd pikachu-ai
   ```
2. Create `backend/.env` on the server (never commit it):
   ```env
   APP_ENV=production
   LOCAL_API_SECRET=<generate-a-long-random-secret>
   FRONTEND_URL=https://<your-vercel-app>.vercel.app
   MYSQL_PASSWORD=<strong-mysql-password>
   MYSQL_DATABASE=pikachu_ai
   YOUTUBE_CLIENT_ID=<your-google-client-id>
   YOUTUBE_CLIENT_SECRET=<your-google-client-secret>
   YOUTUBE_REDIRECT_URI=https://api.<your-domain>.com/api/youtube/callback
   AUTO_START_SCHEDULER=true
   ```
3. Start MySQL, Ollama, and FastAPI worker:
   ```bash
   docker compose up -d --build
   docker exec -it pikachu_ollama ollama pull qwen3:4b
   ```
4. Place an HTTPS reverse proxy (e.g., Caddy or Nginx + Let's Encrypt) in front of `127.0.0.1:8765`:
   ```caddyfile
   api.your-domain.com {
       reverse_proxy 127.0.0.1:8765
   }
   ```
5. Add `https://api.<your-domain>.com/api/youtube/callback` as an Authorized Redirect URI in Google Cloud Console.

---

## 3. Deploy Frontend to Vercel
1. Import the GitHub repository in **Vercel**.
2. Set **Root Directory** to `frontend`.
3. Add Environment Variable in Vercel Project Settings:
   - `VITE_API_BASE_URL` = `https://api.<your-domain>.com/api`
4. Deploy! Vercel uses [frontend/vercel.json](file:///c:/Users/LENOVO/OneDrive/Desktop/pikachu/frontend/vercel.json) automatically.
5. Open your Vercel URL on mobile or laptop, click **Auth** (key icon), and enter your `LOCAL_API_SECRET` once to authenticate API requests (`X-Pikachu-Token`).

---

## 4. Free-Tier & Commercial-Use Disclosures
- **Vercel Hobby**: Free for personal/non-commercial projects; commercial use requires Vercel Pro.
- **Google YouTube Data API v3**: Free quota (10,000 units/day); public uploads require Google API Services compliance verification if your Google Cloud project was created after July 28, 2020.
- **TTS**: `edge-tts` / `gTTS` are used for convenience; for guaranteed commercial-use rights at scale, use offline `espeak-ng` or a licensed Telugu TTS voice.
- **Visuals & Music**: 100% original procedural 2D SVG/PNG characters and CC0 synthesized BGM generated locally.
