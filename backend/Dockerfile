# PIKACHU AI — Persistent Linux Backend Worker (FastAPI + FFmpeg + Telugu TTS/Fonts + APScheduler)
FROM python:3.11-slim

ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Kolkata

RUN apt-get update && apt-get install -y --no-install-recommends \
    ffmpeg \
    espeak-ng \
    fonts-noto-core \
    fonts-noto-extra \
    curl \
    tzdata \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY database /app/database

RUN mkdir -p /app/storage/scripts /app/storage/storyboards /app/storage/characters \
    /app/storage/backgrounds /app/storage/scenes /app/storage/animations \
    /app/storage/voices /app/storage/music /app/storage/subtitles \
    /app/storage/thumbnails /app/storage/generated_videos /app/storage/approved_videos \
    /app/storage/published_videos /app/storage/temporary /app/storage/logs \
    /app/storage/reports /app/models

WORKDIR /app/backend
ENV PYTHONPATH=/app/backend

EXPOSE 8765

HEALTHCHECK --interval=30s --timeout=5s --start-period=20s --retries=3 \
  CMD curl -f http://127.0.0.1:8765/api/health || exit 1

CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8765", "--workers", "1"]
