# PIKACHU AI — Troubleshooting

- **Backend unreachable on `127.0.0.1:8765`**: Run `scripts\doctor.bat` and verify Python `.venv` and port `8765`.
- **MySQL connection failed**: Ensure Windows service `MySQL80` is running and `MYSQL_PASSWORD` in `backend\.env` is correct.
- **Telugu subtitles show boxes**: Ensure `C:\Windows\Fonts\Nirmala.ttc` or `NotoSansTelugu-Regular.ttf` is installed.
- **Offline TTS fallback**: Install `espeak-ng` and ensure `espeak-ng -v te "హలో"` works in terminal; otherwise `edge-tts` is used when online.
- **Missed 7:00 AM IST schedule**: If laptop was shut down, PIKACHU AI detects the missed slot on next startup and requests owner approval before late publishing.
