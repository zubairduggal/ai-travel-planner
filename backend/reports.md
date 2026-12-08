# Backend Development & Testing Reports

## Milestone Execution Summary

| Milestone | Status | Test Coverage | GitHub Commit Hash | Date Completed |
| :--- | :--- | :--- | :--- | :--- |
| **M1: Core API Setup** | Completed | Not measured (`pytest-cov` is added in M5); 18/18 tests passed | `3b142a8` | 2026-11-23 |
| **M2: AI Itinerary Engine** | Completed | 99% (34 passed, 1 live skipped) | `0ea88ae` | 2026-11-23 |
| **M3: Geocoding & Verification**| Completed | 97% (54 passed, 1 live passed) | `ac6061f` | 2026-11-23 |
| **M4: Caching & Rate Limit** | Completed | 97% (64 passed, 2 live skipped) | `cfa8744` | 2026-11-23 |
| **M5: Docker & Production** | Completed | 97.03% (64 passed, `black=0`, `flake8=0`) | `b389429` | 2026-11-23 |

---

## Milestone 1 (M1) Report
- **Date:** 2026-11-23
- **Environment:** Windows, Python 3.11.9, virtual env at `backend/.venv`
- **Features Completed:**
  - Project structure initialized per PRD Section 3 (M1 files only; later-milestone files are created in their milestones).
  - `app/core/config.py`: `pydantic-settings` `Settings` loading `.env` (`APP_NAME`, `APP_VERSION`, `APP_ENV`, `DEBUG`, `API_V1_PREFIX`), served through cached `get_settings()`.
  - `app/models/request_schemas.py`: `TripRequestSchema` (PRD 4.1) with validation: `end_date >= start_date`, `budget > 0`, 3-letter currency code (upper-cased), at least one non-empty interest, inclusive `duration_days`.
  - `app/models/response_schemas.py`: `ActivitySchema`, `DayPlanSchema`, `TripItineraryResponseSchema` (PRD 4.1), `HealthResponseSchema`.
  - `GET /api/v1/health` returning `status`, `timestamp` (UTC ISO-8601) and `environment`.
  - `app/main.py`: FastAPI app factory, CORS middleware, v1 router, Swagger `/docs` and ReDoc `/redoc`.
- **Installed versions (pinned in `requirements.txt`):** fastapi 0.165.0, uvicorn 0.54.0, pydantic 2.14.4, pydantic-settings 2.16.3, python-dotenv 1.2.4, pytest 9.2.0, httpx 0.28.1
- **Pytest Output:** (`pytest tests/test_health.py -v`)
  ```text
  tests/test_health.py::test_health_check_returns_200 PASSED
  tests/test_health.py::test_unknown_route_returns_404 PASSED
  tests/test_health.py::test_openapi_docs_available PASSED
  tests/test_health.py::test_trip_request_accepts_prd_example PASSED
  tests/test_health.py::test_trip_request_normalises_currency_case PASSED
  tests/test_health.py::test_trip_request_rejects_invalid_input[override0..8] PASSED (9 cases)
  tests/test_health.py::test_trip_request_requires_all_fields PASSED
  tests/test_health.py::test_response_schema_accepts_prd_sample PASSED
  tests/test_health.py::test_activity_defaults_to_unverified_without_coordinates PASSED
  tests/test_health.py::test_response_schema_rejects_out_of_range_latitude PASSED
  ============================= 18 passed in 0.15s ==============================
  ```
- **Notes / Observations:**
  - `latitude` / `longitude` are optional (`null`) and `verified` defaults to `false` until the M3 geocoding service fills them. The PRD sample response still validates.
  - `travel_style` is accepted as free text, because the PRD only shows `"Moderate"` and does not list allowed values.
  - Committed and pushed to https://github.com/zubairduggal/ai-travel-planner (`main`, commit `3b142a8`, message `feat: complete milestone M1`).
  - Ready for Gemini API integration (M2).

---

## Milestone 2 (M2) Report
- **Date:** 2026-11-23
- **Features Completed:**
  - `app/utils/prompt_templates.py`: System instruction and user prompt builder enforcing real named places, realistic same-day proximity, time slots (`Morning`/`Afternoon`/`Evening`), and budget compliance.
  - `app/services/ai_engine.py`: Async Google Gemini integration (`google-genai==3.6.1`, `client.aio.models.generate_content`) using structured JSON output (`response_mime_type="application/json"`, `response_schema=LLMItinerary`), timeout enforcement (`HttpOptions.timeout` + `asyncio.wait_for`), retry on malformed JSON, server-side `trip_id`/`activity_id` assignment, day sorting, and cost reconciliation.
  - `app/core/exceptions.py`: Standardized JSON error envelope (`{"error": {"code": ..., "message": ...}}`) handling missing API key (`503`), invalid API key (`503`), Gemini quota/429 (`503`), timeouts (`504`), provider errors (`502`), and invalid/malformed responses (`502`).
  - `app/api/v1/endpoints/itinerary.py`: `POST /api/v1/itinerary/generate` wired with FastAPI dependency injection (`Depends(get_ai_engine)`).
  - `tests/test_itinerary_api.py`: 17 tests covering happy path, day sorting, retry-on-malformed-JSON, every error mapping, request validation (`422`), and an opt-in `@pytest.mark.live` test.
- **Installed versions added to `requirements.txt`:** `google-genai==3.6.1`, `pytest-cov==7.1.0`
- **Sample API Response (`POST /api/v1/itinerary/generate`):**
  ```json
  {
    "trip_id": "itinerary_9f8a2b1c",
    "destination": "Hunza Valley, Pakistan",
    "duration_days": 2,
    "total_estimated_cost": 80.5,
    "currency": "USD",
    "days": [
      {
        "day_number": 1,
        "title": "Arrival & Karimabad Exploration",
        "activities": [
          {
            "activity_id": "act_01",
            "time_slot": "Morning",
            "title": "Visit Baltit Fort",
            "description": "Explore the 700-year-old historic fort overlooking the valley.",
            "category": "Historical",
            "estimated_cost": 15.0,
            "latitude": null,
            "longitude": null,
            "verified": false
          }
        ]
      }
    ]
  }
  ```
- **Pytest & Coverage Output:** (`pytest --cov=app --cov-report=term-missing -v`)
  ```text
  tests/test_health.py (18 passed)
  tests/test_itinerary_api.py (16 passed, 1 skipped [live test requires RUN_LIVE_TESTS=1 + GEMINI_API_KEY])
  TOTAL: 268 statements, 1 missed, 99% coverage
  ======================== 34 passed, 1 skipped in 0.51s ========================
  ```
- **Notes / Observations:**
  - Verified against installed `google-genai==3.6.1` API directly; default model set to `gemini-3.8-flash` (configurable via `GEMINI_MODEL` in `.env`).
  - `latitude`/`longitude` remain `null` and `verified` stays `false` until M3 geocoding populates them.
  - Ready for Geocoding & Location Verification Service (M3).

---

## Milestone 3 (M3) Report
- **Date:** 2026-11-23
- **Features Completed:**
  - `app/utils/distance_calculator.py`: Haversine great-circle distance calculator (`EARTH_RADIUS_KM = 6371.0088`), travel time estimator, and `evaluate_day_feasibility(...)` flagging consecutive verified legs exceeding `MAX_SAME_DAY_DISTANCE_KM` (default `50 km`).
  - `app/services/geocoding_service.py`: OpenStreetMap Nominatim (`/search?format=jsonv2&limit=1`) location verification with custom `User-Agent`, global async 1 req/sec rate-limit throttle (`nominatim_min_interval_seconds = 1.05`), local query cache, activity title cleaning (`extract_place_name`), destination `viewbox` biasing, and optional Google Places API (New) fallback (`X-Goog-FieldMask: places.displayName,places.location`).
  - Integrated geocoding + same-day Haversine feasibility directly into `POST /api/v1/itinerary/generate` (`latitude`, `longitude`, `verified` on activities; `total_distance_km`, `feasible`, `distance_warnings` on days).
  - `app/api/v1/endpoints/weather.py`: `GET /api/v1/weather` proxy powered by Open-Meteo (no API key required) with WMO weather condition descriptions and timeout/upstream error handling (`504`/`502`).
  - `tests/test_geocoding.py`: 21 tests (20 unit/mocked integration + 1 live Nominatim precision test).
- **Live Nominatim GPS Precision Verification:**
  | Query | Resolved Coordinates | Reference Coordinates | Haversine Error |
  | :--- | :--- | :--- | :--- |
  | Baltit Fort, Hunza, Pakistan | `(36.325523, 74.669892)` | `(36.3256, 74.6678)` | **0.19 km** |
  | Faisal Mosque, Islamabad, Pakistan | `(33.729985, 73.037342)` | `(33.7295, 73.0372)` | **0.06 km** |
  | Eiffel Tower, Paris, France | `(48.85826, 2.294501)` | `(48.8584, 2.2945)` | **0.02 km** |
  - **Hit rate:** 3/3 (100%), **Mean GPS error:** 0.09 km.
- **Pytest & Coverage Output:** (`pytest --cov=app --cov-report=term-missing -v`)
  ```text
  tests/test_health.py (18 passed)
  tests/test_itinerary_api.py (16 passed, 1 live skipped)
  tests/test_geocoding.py (20 passed, 1 live passed with RUN_LIVE_TESTS=1)
  TOTAL: 538 statements, 18 missed, 97% coverage
  ======================== 54 passed, 2 skipped in 0.93s ========================
  ```
- **Notes / Observations:**
  - Unverified places safely keep `latitude: null`, `longitude: null`, `verified: false` (never fake `0.0, 0.0`), and geocoding HTTP failures never crash itinerary generation.
  - Ready for Caching, Rate Limiting & Slot Regeneration (M4).

---

## Milestone 4 (M4) Report
- **Date:** 2026-11-23
- **Features Completed:**
  - `app/services/cache_service.py`: Multi-backend async caching (`DiskCacheBackend` using a dedicated single-thread executor so SQLite never blocks FastAPI's event loop or leaks Windows file handles, `RedisCacheBackend` via `redis.asyncio` with graceful fallback on connection failure, and `MemoryCacheBackend` for isolated tests) with deterministic SHA-256 normalized cache keys (`build_itinerary_cache_key`).
  - `app/core/security.py`: SlowAPI rate-limiting middleware enforcing `5/day` on `POST /api/v1/itinerary/generate` and `20/day` on `POST /api/v1/itinerary/regenerate-slot` per user (`X-User-Id`) or client IP (`X-Forwarded-For` / remote IP), returning standardized `429 Too Many Requests` (`RATE_LIMIT_EXCEEDED`), plus constant-time `X-API-Key` header authentication (`verify_api_key`) when `API_KEY` is configured.
  - `POST /api/v1/itinerary/regenerate-slot`: Stateless single-activity replacement endpoint (`RegenerateSlotRequestSchema`) calling Gemini (`LLMActivity` structured output) and geocoding verification without regenerating the full trip.
  - `X-Cache: HIT | MISS` response header added to `POST /api/v1/itinerary/generate`.
  - `tests/test_cache_security_slot.py`: 10 tests covering cache normalization, DiskCache/Redis/Memory backends, `< 50ms` DiskCache latency benchmark, 5/day rate-limit enforcement (`429`), `X-API-Key` authentication (`401`), and `/regenerate-slot` with geocoding & error handling.
- **Installed versions added to `requirements.txt`:** `diskcache==5.6.3`, `redis==8.2.0`, `slowapi==0.1.10`
- **Performance & Rate-Limit Verification:**
  - **Real SQLite DiskCache hit latencies:** `[6.80 ms, 6.19 ms, 4.37 ms]` → **5.79 ms average** (target: `< 50 ms`).
  - **Rate limit enforcement:** Requests 1–5 from same IP returned `200 OK`; request 6 returned **`429 Too Many Requests`** (`RATE_LIMIT_EXCEEDED`); isolated separate user/IP returned `200 OK`.
- **Pytest & Coverage Output:** (`pytest --cov=app --cov-report=term-missing -q`)
  ```text
  tests/test_health.py (18 passed)
  tests/test_itinerary_api.py (16 passed, 1 live skipped)
  tests/test_geocoding.py (20 passed, 1 live skipped)
  tests/test_cache_security_slot.py (10 passed)
  TOTAL: 801 statements, 23 missed, 97% coverage
  64 passed, 2 skipped in 1.10s
  ```
- **Notes / Observations:**
  - Discovered and fixed a Windows-specific `diskcache` SQLite thread-local handle lock by isolating DiskCache I/O onto a dedicated single-thread executor (`DiskCacheBackend._ensure_cache`), ensuring clean shutdown and consistent ~5 ms cache hits.
  - Ready for Integration Testing, Docker & Production Readiness (M5).

---

## Milestone 5 (M5) Report — Final Release Audit (`v1.0.0`)
- **Date:** 2026-11-23
- **Features Completed:**
  - `backend/Dockerfile` & `backend/.dockerignore`: Multi-stage lightweight `python:3.11-slim` production container (stage 1 builds wheels; stage 2 installs offline wheels, creates non-root `appuser`, exposes port `8000`, includes `HEALTHCHECK` against `/api/v1/health`).
  - `.github/workflows/backend-ci.yml`: Automated GitHub Actions pipeline running on push/PR to `main` — `lint-and-test` (`black --check`, `flake8`, `pytest --cov=app --cov-fail-under=85`) followed by `docker-build` (`docker build -t ai-travel-planner-backend:ci ./backend`).
  - `backend/pyproject.toml` & `backend/.flake8`: Standardized 88-char formatting (`black==26.10.1`), linting (`flake8==7.5.0`), and coverage (`fail_under = 85`).
  - Finalized OpenAPI documentation (`app/main.py`): version `1.0.0`, full API description, structured `openapi_tags` (`Health`, `Itinerary`, `Weather`), verified Swagger UI (`/docs`), ReDoc (`/redoc`), and `/openapi.json` routes/tags in `tests/test_health.py`.
- **Quality Gate Results:**
  ```text
  black --check app tests   -> 29 files would be left unchanged (exit 0)
  flake8 app tests          -> 0 warnings / 0 errors (exit 0)
  pytest --cov=app --cov-fail-under=85 -> 64 passed, 2 skipped | 97.03% coverage (exit 0)
  ```
- **Notes / Observations:**
  - Local `docker build` was not executed because Docker Desktop's engine daemon (`dockerDesktopLinuxEngine`) was stopped on this machine; `docker-build` is configured to run automatically in GitHub Actions CI upon push and can be run locally once Docker Desktop is started.
  - All 5 milestones (M1–M5) are complete and tagged `v1.0.0`.

---

## Post-M5 Security Audit & Local Docker Verification (`v1.0.1`)
- **Date:** 2026-11-23
- **Vulnerabilities & Bugs Identified and Fixed (M1–M5 Audit):**
  1. **Rate-limit bypass via spoofable headers (`app/core/security.py`):** Removed untrusted `X-User-Id` override and gated `X-Forwarded-For` behind opt-in `TRUST_PROXY_HEADERS=true` with `ipaddress.ip_address` validation.
  2. **Unbounded trip duration & payload DoS (`app/models/request_schemas.py`):** Added strict caps (`MAX_TRIP_DURATION_DAYS = 14`, `MAX_INTERESTS_COUNT = 15`, `MAX_EXISTING_TITLES_COUNT = 50`, `MAX_BUDGET = 1_000_000`, `allow_inf_nan=False`) and control-character stripping.
  3. **Unprotected weather proxy (`app/api/v1/endpoints/weather.py`):** Added SlowAPI rate limiting (`60/hour`), `verify_api_key`, `follow_redirects=False`, and resilient parsing returning `502` on malformed upstream JSON.
  4. **CORS, security headers & unhandled exception handler (`app/main.py`, `app/core/exceptions.py`):** Configurable `CORS_ALLOW_ORIGINS`, restricted methods/headers, added `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`, `Cache-Control: no-store` on errors, and catch-all `500` handler preventing traceback leakage.
  5. **Bounded geocoding cache (`app/services/geocoding_service.py`):** Replaced unbounded `dict` with bounded `OrderedDict` LRU (`GEOCODING_CACHE_MAX_ENTRIES = 2000`) + `follow_redirects=False`.
  6. **Clean shutdown lifecycle (`app/main.py`):** Lifespan closes initialized cache backends on shutdown and logs a warning if `API_KEY` is unset in production.
  7. **Prompt-injection hardening (`app/utils/prompt_templates.py`):** Wrapped untrusted user parameters in `<user_request_data>` tags with explicit system-level non-override rules.
  8. **Production Docker image hygiene (`requirements.txt` vs `requirements-dev.txt`, `Dockerfile`):** Removed dev/test tools (`pytest`, `black`, `flake8`) from the production Docker image and removed the external `# syntax=` frontend pull.
  9. **Safe logging & `python -O` safety (`app/services/ai_engine.py`, `app/utils/distance_calculator.py`, `app/core/config.py`):** Sanitized Gemini error logs, replaced `assert` statements in runtime paths, and enforced `https://` for upstream URLs.
- **Verified Local Docker Build & Live Container Smoke Test:**
  ```text
  Image:          ai-travel-planner-backend:1.0.0 (356MB)
  Container User: uid=1000(appuser) gid=1000(appgroup) (non-root)
  GET /api/v1/health -> 200 OK {"status":"ok","environment":"production",...}
  Security Headers   -> X-Content-Type-Options: nosniff, X-Frame-Options: DENY
  GET /docs          -> 200 OK
  Dev tools in prod  -> PYTEST_IN_PROD=False
  ```
- **Final Hardened Quality Gate:**
  ```text
  black --check app tests -> 29 files would be left unchanged (exit 0)
  flake8 app tests        -> 0 errors (exit 0)
  pytest --cov=app --cov-fail-under=85 -> 67 passed, 2 skipped | 95.34% coverage (exit 0)
  ```

---

## Live Gemini Verification & Model Failover Update
- **Date:** 2026-11-23
- **Live Integration Findings & Improvement:**
  - Tested live Gemini API end-to-end; `gemini-3.8-flash` experienced temporary `503 UNAVAILABLE` high-demand spikes where SDK default retries (`attempts=5`, `max_delay=60s`) caused `504` timeouts.
  - Updated `app/core/config.py` and `app/services/ai_engine.py`:
    - Set default `GEMINI_MODEL=gemini-3.5-flash-lite` (fast ~3.3s structured JSON generation) with automatic `503` failover to `GEMINI_FALLBACK_MODEL=gemini-3.8-flash`.
    - Capped SDK internal retries (`HttpRetryOptions(attempts=2, max_delay=4.0)`) so failover happens quickly instead of timing out.
    - Added unit test `test_generate_itinerary_falls_back_on_503_unavailable` bringing `app/services/ai_engine.py` to **100% coverage**.
- **Full Suite Verification (0 skipped — Unit + Mock + Live Gemini + Live Nominatim):**
  ```text
  black --check app tests -> 29 files would be left unchanged (exit 0)
  flake8 app tests        -> 0 errors (exit 0)
  RUN_LIVE_TESTS=1 pytest --cov=app --cov-fail-under=85 -v -> 70 passed in 9.30s | 95.73% coverage
  ```
- **Security Check:** `backend/.env` remains strictly gitignored and is never committed to GitHub.

---

---

## Deploy-Readiness Audit (2026-12-08, branch `feat/travel-modes-and-real-comparisons`)
- **Scope:** full backend + frontend review, automated scanners, secret scan, and deployment config review.
- **Verified results (run on this machine):**
  ```text
  black --check app tests  -> clean
  flake8 app tests         -> 0 errors
  pytest --cov=app         -> 115 passed, 2 skipped | 92.76% coverage (gate 85%)
  bandit -r app            -> 0 issues (low/medium/high)
  pip-audit requirements   -> 1 advisory (diskcache, see below)
  flutter analyze          -> No issues found
  flutter test             -> 53 passed, 1 skipped
  flutter build web --release -> success
  secret scan (tracked files + full git history) -> no keys/keystores/.env committed
  ```
- **Issues found and fixed:**
  1. **Dockerfile ignored `$PORT`** (hard-coded 8000 in `CMD` and `HEALTHCHECK`), which breaks PaaS hosts that inject a port. Now `sh -c "exec uvicorn ... --port ${PORT:-8000}"`; verified locally by starting the same command with `PORT=8123` (health 200, `/docs` 404 in production).
  2. **Insecure production config was silent** except for a missing `API_KEY`. `app/main.py::production_config_warnings` now also warns on wildcard CORS and in-memory rate-limit storage (test added).
  3. **Android release build was signed with debug keys** (`build.gradle.kts` TODO). It now uses `android/key.properties` when present (gitignored), and falls back to debug signing otherwise.
- **Known residual risks / not verified:**
  - **diskcache `PYSEC-2026-2447` / CVE-2025-69872 / GHSA-w8v5-vhqr-4h9v:** no fixed version exists upstream. Mitigated in code by `_NoPickleDisk` (pickle store/fetch rejected, only strings cached); exploitation additionally requires write access to the cache directory. Prefer `CACHE_BACKEND=redis` in production. Re-check when upstream publishes a fix.
  - **Docker image build and Android release build were NOT verified in this session:** Docker Desktop's daemon was not running and no Android SDK is installed. The Dockerfile/Gradle edits are small but untested by a real build; the CI `docker-build` job will exercise the Dockerfile.
  - **Client `API_KEY` is extractable** from a shipped app; it is an abuse barrier, not authentication of users.
  - **Release builds default to localhost** unless `--dart-define=API_BASE_URL=...` is passed (documented in the README Deployment Checklist).
  - Live OpenRouter/Nominatim/Overpass behavior was not re-tested in this session (only mocked tests ran).
  - The untracked `PROJECT_AUDIT_HANDOVER_REPORT.md` claims 2 Gemini strings remain in the frontend; a grep of `frontend/lib` found none (the file is stale in that respect).

## Vercel Deployment (2026-12-09)
- Backend `https://ai-travel-planner-api.vercel.app` and frontend `https://ai-travel-planner-web-neon.vercel.app` deployed from this branch.
- **Root cause of the 404s on the third-party deployment's pattern:** not reproducible here; on this project the real first failure was `ModuleNotFoundError: No module named 'fastapi'` because Vercel installs from `pyproject.toml`, which had no `[project].dependencies`. Fixed by mirroring `requirements.txt` there (guarded by a test). Vercel's runtime also requires Python >= 3.12, so the app runs on 3.12 there while local gates ran on 3.11.9.
- **Verified live:** `/api/v1/health` 200 with security headers; `/docs` and `/openapi.json` 404 (production); CORS allows only the frontend origin; `/api/v1/weather` 401 without/with wrong key and 200 with the key; frontend `/` and JS bundle 200.
- **Not verified:** itinerary generation (needs `OPENROUTER_API_KEY` in the Vercel dashboard), the UI in a real browser, and the app under Python 3.12 beyond the endpoints above. The `API_KEY` is embedded in the public web bundle (extractable) - it is an abuse barrier only.

