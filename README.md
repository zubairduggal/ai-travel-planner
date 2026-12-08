# AI-Powered Travel Planner

Full-stack travel itinerary planning project containing a Python FastAPI backend (`backend/`) and a Flutter mobile/web frontend (`frontend/`).

## Repository Structure

- `backend/` — FastAPI REST API (`GET /api/v1/health`, `POST /api/v1/itinerary/generate`, `POST /api/v1/itinerary/regenerate-slot`, `GET /api/v1/weather`), OpenRouter AI engine, OpenStreetMap Nominatim geocoding, Haversine feasibility checks, caching (`disk`/`redis`/`memory`), SlowAPI rate limiting, and multi-stage `Dockerfile`. See [backend/README.md](backend/README.md) and [backend/reports.md](backend/reports.md).
- `frontend/` — Flutter Material 3 application (`material_ui`, `provider`, `dio`, `flutter_map`, `hive_ce`, `pdf`, `printing`, `share_plus`, `firebase_core`, `firebase_auth`, `google_sign_in`, `sign_in_with_apple`, `firebase_crashlytics`). See [frontend_reports.md](frontend_reports.md).
- `.github/workflows/backend-ci.yml` — Backend CI (`black --check`, `flake8`, `pytest --cov=app --cov-fail-under=85`, `docker build`).
- `.github/workflows/frontend-ci.yml` — Frontend CI (`flutter analyze`, `flutter test -r expanded`, `flutter build apk --debug`).

## Running the Backend

Requirements: Python 3.11+ (or Docker) and an OpenRouter API key for live itinerary generation.

```powershell
cd backend
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-dev.txt
Copy-Item .env.example .env
# Edit .env and set OPENROUTER_API_KEY
.\.venv\Scripts\python.exe -m uvicorn app.main:app --reload
```

Endpoints when running locally:
- Health check: `http://127.0.0.1:8000/api/v1/health`
- Swagger UI: `http://127.0.0.1:8000/docs`
- ReDoc: `http://127.0.0.1:8000/redoc`

### Backend Quality Checks

```powershell
cd backend
.\.venv\Scripts\python.exe -m black --check app tests
.\.venv\Scripts\python.exe -m flake8 app tests
.\.venv\Scripts\python.exe -m pytest --cov=app --cov-report=term-missing --cov-fail-under=85 -v
```

### Backend Docker Build & Run

```powershell
docker build -t ai-travel-planner-backend ./backend
docker run --rm -p 8000:8000 --env-file ./backend/.env ai-travel-planner-backend
```

## Running the Frontend

Requirements: Flutter SDK (verified with Flutter 3.50.1 / Dart 3.14.0).

```powershell
cd frontend
flutter pub get
flutter analyze
flutter test -r expanded
```

Optional overrides at runtime via `--dart-define`:
- `API_BASE_URL` (defaults to `http://10.0.2.2:8000` on Android, `http://127.0.0.1:8000` on Web/iOS/Desktop)
- `API_KEY` (optional `X-API-Key` header value)
- `RUN_LIVE_E2E=true` (enables `frontend/test/live_backend_e2e_test.dart` against a running local backend)

## Deployment Checklist

**Backend (Docker, `backend/Dockerfile`)** — the container listens on `$PORT` (default `8000`). Set these environment variables on the host:

| Variable | Production value |
| :--- | :--- |
| `APP_ENV` | `production` (disables `/docs`, `/redoc`, `/openapi.json`) |
| `OPENROUTER_API_KEY` | your key (required for generation) |
| `API_KEY` | strong secret; clients must send it as `X-API-Key` |
| `CORS_ALLOW_ORIGINS` | JSON array, e.g. `["https://app.example.com"]` (default `*` logs a warning) |
| `TRUST_PROXY_HEADERS` | `true` only behind a trusted reverse proxy |
| `RATE_LIMIT_STORAGE_URI` / `CACHE_BACKEND` / `REDIS_URL` | Redis when running more than one worker/replica |

The server logs a startup warning for each insecure production setting above. Serve it over HTTPS (Android release builds block cleartext `http://`).

**Frontend** — release builds must be given the backend URL, otherwise they fall back to localhost defaults:

```powershell
flutter build web --release --dart-define=API_BASE_URL=https://api.example.com --dart-define=API_KEY=<same as backend API_KEY>
flutter build appbundle --release --dart-define=API_BASE_URL=https://api.example.com --dart-define=API_KEY=<same as backend API_KEY>
```

Note: `API_KEY` compiled into a client app can be extracted from it; treat it as a coarse abuse barrier, not a user credential.

**Android signing** — create `frontend/android/key.properties` (gitignored) with `storeFile`, `storePassword`, `keyAlias`, `keyPassword`. Without it, release builds fall back to debug signing and are **not** Play Store-uploadable.

**Firebase** — `google-services.json` / `GoogleService-Info.plist` are gitignored and must be added locally for Firebase Auth/Crashlytics; without them the app runs in Guest mode.

### Vercel deployment (verified 2026-12-09)

- **Backend** (`backend/`, project `ai-travel-planner-api`): Vercel's zero-config FastAPI detection finds `app/main.py`. Vercel installs from `pyproject.toml` (not `requirements.txt`) and requires Python 3.12 (`backend/.python-version`); `tests/test_dependency_sync.py` keeps `pyproject.toml` dependencies equal to `requirements.txt`. Do **not** add a catch-all rewrite to `/api/index` - it is unnecessary here.
- **Env vars (Production):** `APP_ENV=production`, `API_KEY`, `CACHE_BACKEND=memory`, `TRUST_PROXY_HEADERS=true`, `CORS_ALLOW_ORIGINS=["<frontend origin>"]`, and `OPENROUTER_API_KEY` (set in the dashboard). Memory cache/rate limits are per-instance on serverless; use Redis to share them.
- **Frontend** (project `ai-travel-planner-web`): build with `--dart-define=API_BASE_URL=<backend url> --dart-define=API_KEY=<key>`, then deploy `frontend/build/web` as a static site with an SPA fallback rewrite to `index.html`.
- **Windows/Git Bash gotcha:** `vercel curl /path` gets rewritten to a `C:/...` path; set `MSYS_NO_PATHCONV=1`.

