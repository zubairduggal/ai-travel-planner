<h1 align="center">AI Travel Planner</h1>

<p align="center">
  <b>Full-stack AI-powered travel itinerary planner built with FastAPI &amp; Flutter (Android + Web).</b>
</p>

<p align="center">
  <a href="https://github.com/zubairduggal/ai-travel-planner/actions/workflows/backend-ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/zubairduggal/ai-travel-planner/backend-ci.yml?style=flat-square&label=Backend%20CI" alt="Backend CI" />
  </a>
  <a href="https://github.com/zubairduggal/ai-travel-planner/actions/workflows/frontend-ci.yml">
    <img src="https://img.shields.io/github/actions/workflow/status/zubairduggal/ai-travel-planner/frontend-ci.yml?style=flat-square&label=Frontend%20CI" alt="Frontend CI" />
  </a>
  <img src="https://img.shields.io/badge/FastAPI-0.165-009688?style=flat-square&logo=fastapi" alt="FastAPI" />
  <img src="https://img.shields.io/badge/Flutter-3.x-02569B?style=flat-square&logo=flutter" alt="Flutter" />
  <img src="https://img.shields.io/badge/Gemini-AI-4285F4?style=flat-square&logo=google" alt="Gemini AI" />
  <img src="https://img.shields.io/badge/Firebase-Auth-FFCA28?style=flat-square&logo=firebase" alt="Firebase Auth" />
</p>

---

## Key Features
- **AI Itinerary Generation:** Day-by-day plans powered by Google Gemini (`gemini-3.5-flash-lite` with automatic `gemini-3.8-flash` fallback) and strict Pydantic JSON schema validation.
- **Per-Day & Per-Slot Regeneration:** Swap a single activity or regenerate an entire day without rebuilding the whole trip.
- **GPS Verification & Maps:** OpenStreetMap Nominatim geocoding, Haversine same-day distance feasibility warnings, interactive `flutter_map` pins/polylines, and external Google/Apple Maps navigation.
- **Weather & Currency:** Live Open-Meteo weather forecasts and multi-currency budget conversion.
- **Offline & Export:** Local trip caching, expense tracker, and PDF itinerary export.
- **Security & Performance:** Firebase ID token verification (with automatic 401 token refresh), optional `X-API-Key`, Redis/DiskCache caching, and UID/IP-based SlowAPI rate limiting.

---

## Architecture

| Layer | Tech Stack | Location |
| :--- | :--- | :--- |
| **Frontend** | Flutter (Material 3, Provider, Dio, `flutter_map`, Firebase Auth) | `frontend/` |
| **Backend** | FastAPI, Pydantic v2, Google GenAI SDK, SlowAPI, DiskCache/Redis | `backend/` |
| **CI/CD** | GitHub Actions (`backend-ci.yml`, `frontend-ci.yml`), Render, Vercel | `.github/`, `render.yaml`, `frontend/vercel.json` |

---

## API Endpoints (`/api/v1`)

| Method | Endpoint | Auth | Description |
| :--- | :--- | :--- | :--- |
| `GET` | `/api/v1/health` | Public | Server readiness check |
| `POST` | `/api/v1/itinerary/generate` | Firebase / API Key | Generate cached, geocoded itinerary |
| `POST` | `/api/v1/itinerary/regenerate-slot` | Firebase / API Key | Regenerate a single activity slot |
| `POST` | `/api/v1/itinerary/regenerate-day` | Firebase / API Key | Regenerate a single day |
| `GET` | `/api/v1/weather` | Firebase / API Key | Daily forecast proxy (Open-Meteo) |

---

## Local Setup

### 1. Backend
```bash
cd backend
cp .env.example .env   # Add GEMINI_API_KEY
pip install -r requirements-dev.txt
uvicorn app.main:app --reload --port 8000
```
Run tests & lint:
```bash
pytest
flake8 app tests
```

### 2. Frontend (Android / Web)
```bash
cd frontend
flutter pub get
flutter run --dart-define=API_BASE_URL=http://127.0.0.1:8000
```

---

## Deployment

### Backend (Render)
1. Connect this repository in Render using **`render.yaml`** (Blueprint).
2. Set environment variables:
   - `GEMINI_API_KEY`: Your Google Gemini API key.
   - `CORS_ALLOW_ORIGINS`: JSON array of your Vercel URL, e.g. `["https://your-app.vercel.app"]`.
   - `FIREBASE_AUTH_ENABLED=true` & `FIREBASE_PROJECT_ID=<your-project-id>`.
   - Upload your Firebase service-account JSON as a Render **Secret File** at `/etc/secrets/firebase-service-account.json` and set `GOOGLE_APPLICATION_CREDENTIALS=/etc/secrets/firebase-service-account.json`.

### Frontend (Vercel)
```bash
cd frontend
flutter build web --release --dart-define=API_BASE_URL=https://your-backend.onrender.com
```
Deploy `frontend/build/web` to Vercel (SPA routing is preconfigured in `frontend/vercel.json`).

---

## Documentation
- [Backend Milestone Reports](docs/backend_reports.md)
- [Frontend Milestone Reports](docs/frontend_reports.md)
