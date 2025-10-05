# telesheetreport

Telegram → Google Sheets → Manual PDF Reporting

## What this repo does
- Web app (Flask) where users can provide:
  - Telegram Bot Token
  - Google Sheet URL
  - Upload Google Service Account JSON
- The app collects Telegram messages to the provided Google Sheet.
- Users can manually generate/download a PDF report from the dashboard.

## Quick start (deploy to Render)
1. Push this repo to GitHub.
2. Create a free Render account and connect GitHub.
3. Create a new Web Service:
   - Build Command: `pip install -r requirements.txt`
   - Start Command: `gunicorn app:app`
4. Add environment variable `FLASK_SECRET_KEY`.
5. Deploy and open the app URL.

## Notes
- Do NOT commit any real service account JSON or tokens to the repo.
- Users upload their JSON via the web UI at runtime.
