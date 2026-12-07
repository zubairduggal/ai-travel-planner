# AI Travel Planner

Full-stack AI-powered travel itinerary planner with a **FastAPI** backend and **Flutter** frontend (Android + Web).

## Architecture

- **Frontend (`frontend/`):** Flutter (Material 3, Provider, Dio, `flutter_map` OpenStreetMap, Firebase Auth, offline caching).
- **Backend (`backend/`):** FastAPI (Python 3.11+), Google Gemini itinerary generation, Nominatim geocoding + Haversine distance validation, Open-Meteo weather proxy, DiskCache/Redis caching, SlowAPI rate limiting, and `X-API-Key` / Firebase ID token verification.

## Quick Start

### Backend
```bash
cd backend
cp .env.example .env
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

### Frontend
```bash
cd frontend
flutter pub get
flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

## Key Environment Variables (`backend/.env`)
- `GEMINI_API_KEY`: Google Gemini API key
- `CORS_ALLOW_ORIGINS`: JSON array of allowed origins (e.g. `["https://your-app.vercel.app"]`)
- `API_KEY` / `FIREBASE_AUTH_ENABLED`: Optional API key and/or Firebase ID token auth
- `REDIS_URL`: Optional Redis URL for caching and rate limiting

## Deployment
- **Backend (Render):** Use root `render.yaml` (`uvicorn app.main:app --host 0.0.0.0 --port $PORT`).
  - To enable Firebase Auth on Render: set `FIREBASE_AUTH_ENABLED=true`, `FIREBASE_PROJECT_ID=<your-project-id>`, upload your Firebase service-account JSON as a Render **Secret File** at `/etc/secrets/firebase-service-account.json`, and set `GOOGLE_APPLICATION_CREDENTIALS=/etc/secrets/firebase-service-account.json`.
- **Frontend (Vercel):** Build with `flutter build web --release --dart-define=API_BASE_URL=https://your-backend.onrender.com` and deploy `frontend/build/web` (configured with `frontend/vercel.json`).

## Reports
- [Backend Reports](docs/backend_reports.md)
- [Frontend Reports](docs/frontend_reports.md)
