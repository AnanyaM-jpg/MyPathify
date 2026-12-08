# mypathify V9 — restricted product showcase
Keep this repository PRIVATE. Contains private draft assessment keys. For investor demonstrations using sample responses only; not validated for student use.

## Render configuration
Create a Python Web Service from this private GitHub repository.
- Build command: `pip install -r requirements.txt`
- Start command: `gunicorn --bind 0.0.0.0:$PORT --workers 1 --threads 2 'cloud_app:application_factory()'`
- Health check path: `/healthz`
- Set `DEMO_PASSWORD` in Render Environment to a new strong random ASCII password, at least 20 characters, no whitespace or colon. Do not commit it to GitHub.
- `RENDER_EXTERNAL_URL` supplies the HTTPS origin automatically; for a custom domain set `APP_ORIGIN` to the exact HTTPS origin.
- Username: `viewer`. Share password privately only with authorized demo viewers.

All content and evaluation routes require authentication, except the health endpoint. Analytics/admin and persistence are disabled. No app-level response storage; hosting infrastructure may keep operational logs. No production security or psychometric validation is claimed. Shared password access is intended only for limited demos, not student deployment. No admission or ranking decisions.

Local verification: `python cloud_selftest.py` (no external dependencies for these checks).
