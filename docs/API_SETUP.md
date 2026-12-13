# PIKACHU AI — YouTube API Setup Guide

## YouTube Data API v3 & YouTube Analytics API
1. Open Google Cloud Console and create a project.
2. Enable **YouTube Data API v3** and **YouTube Analytics API**.
3. Configure the OAuth consent screen and add your Google account as an authorized Test User (if in Testing mode).
4. Create **OAuth 2.0 Client ID** (Web application) with redirect URI:
   `http://127.0.0.1:8765/api/youtube/callback`
5. Set `YOUTUBE_CLIENT_ID` and `YOUTUBE_CLIENT_SECRET` in `backend\.env`.
6. In PIKACHU AI → **YouTube**, click **Connect YouTube Channel (OAuth 2.0)** and complete consent.
7. All uploaded videos set `status.selfDeclaredMadeForKids = true`.
8. Scheduled publishing uploads as `private` with `status.publishAt` converted from `7:00 AM IST` to `01:30 AM UTC`.
