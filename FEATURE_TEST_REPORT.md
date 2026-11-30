# AI Travel Planner — Complete Feature Inventory, 504 Diagnosis & Test Report

- **Branch:** `chore/backend-cleanup` (`c0d6839`)
- **Audit Date:** 2026-11-24
- **Scope:** Full backend (`backend/app/api/v1/endpoints/`, `backend/app/services/`) and frontend (`frontend/lib/screens/`, `frontend/lib/services/`) feature inventory, 504 timeout root-cause investigation, automated test suites, live API smoke tests, OpenRouter free-model benchmarks, and headless Chrome DevTools E2E verification.
- **Secret Hygiene:** `backend/.env` was never opened, printed, copied, edited, or committed.

---

## 1. Complete Feature Inventory (From Actual Codebase)

### Codebase Files Audited
- **Backend Endpoints (3):** `health.py`, `itinerary.py`, `weather.py`
- **Backend Services (4):** `ai_engine.py`, `cache_service.py`, `geocoding_service.py`, `weather_service.py`
- **Frontend Screens & Sheets (12):** `welcome_screen.dart`, `auth_screen.dart`, `main_shell.dart`, `saved_trips_screen.dart`, `trip_creation_screen.dart`, `loading_screen.dart`, `itinerary_screen.dart`, `slot_editor_sheet.dart`, `map_screen.dart`, `expense_screen.dart`, `add_expense_sheet.dart`, `profile_screen.dart`
- **Frontend Services (5):** `api_service.dart`, `auth_service.dart`, `currency_service.dart`, `export_service.dart`, `storage_service.dart`

### Numbered Feature Inventory Table

| # | Feature | Where to Access in UI (exact screen/button path) | Backend Endpoint / Service | Current Status |
|---|---|---|---|---|
| 1 | **Server Health Check & Security Headers** | No dedicated button (used internally by `ApiService.checkHealth()` and Docker `HEALTHCHECK`) | `GET /api/v1/health` (`health.py`, `main.py` security middleware) | **Working** |
| 2 | **Onboarding & Guest Mode** | App launch → `WelcomeScreen` → **Explore as Guest** button (lands on `MainShell` tab 1: `Create Trip`) | Frontend-only (`AuthProvider`, `welcome_screen.dart`) | **Working** |
| 3 | **Email/Password, Google & Apple Auth** | `WelcomeScreen` → **Sign In / Create Account** (or `Profile` tab → **Sign In / Create Account**) → `AuthScreen` | Frontend Firebase SDK (`auth_service.dart`, `auth_screen.dart`, `main.dart`) | **Config-Dependent** *(Firebase config files `google-services.json`, `GoogleService-Info.plist`, `firebase_options.dart` are not present; fails gracefully with Guest Mode banner)* |
| 4 | **Trip Preference Capture & Local Validation** | `MainShell` bottom bar → **Create Trip** tab → `TripCreationScreen` (Destination, Date Range Picker / Quick Chips `2/3/5/7 Days`, Budget, Currency `USD/EUR/PKR/AED/GBP`, Travel Style, Interests) → **Generate AI Itinerary** | `TripRequestSchema` (`request_schemas.py`), `trip_creation_screen.dart` | **Working** *(Note: Destination field is plain text, no autocomplete)* |
| 5 | **AI Day-by-Day Itinerary Generation** | `TripCreationScreen` → **Generate AI Itinerary** → `LoadingScreen` (animated ticker, **Cancel** button, **Retry** / **Edit Preferences** on error) → `ItineraryScreen` | `POST /api/v1/itinerary/generate` (`itinerary.py`, `ai_engine.py` via OpenRouter) | **Working** *(504 timeout risk on 3+ day uncached trips with default `nvidia/nemotron-3.5-super-vl:free` at `60s` timeout — see Section 2)* |
| 6 | **Itinerary Response Caching (DiskCache / Redis / Memory)** | Automatic on `POST /api/v1/itinerary/generate`; shows **Instant Cache** badge in `ItineraryScreen` summary header when `X-Cache: HIT` | `cache_service.py` (`DiskCacheBackend`, `RedisCacheBackend`, `MemoryCacheBackend`), `itinerary.py` | **Working** *(Verified `51.81s MISS` → `12.8ms HIT`)* |
| 7 | **Rate Limiting & Optional API Key Auth** | Transparent on API calls; friendly error messages in `ApiService._friendlyMessage` (`RATE_LIMIT_EXCEEDED`, `UNAUTHORIZED`) | `security.py` (SlowAPI `5/day` generate, `20/day` slot, `60/hour` weather; optional `X-API-Key`) | **Config-Dependent** *(Rate limiting active; `X-API-Key` auth is disabled unless `API_KEY` is set in `.env`)* |
| 8 | **Location Verification (OSM Nominatim + Optional Google Places) & Haversine Feasibility** | Shown on every `ActivityCard` (`Verified GPS` / `Location unverified`), Day header distance chip (`6.2 km`), and red `Long travel distance detected` warning banner in `ItineraryScreen` | `geocoding_service.py`, `distance_calculator.py` | **Working** *(Google Places fallback is Config-Dependent; Nominatim misses titles starting with `"Arrive at"` / `"Depart from"` or containing parenthetical aliases like `"(Lawrence Gardens)"`)* |
| 9 | **Day-by-Day Tabbed Itinerary Viewer** | Auto-opens after generation, or `My Trips` tab → tap any saved trip → `ItineraryScreen` (Day 1..N tabs, summary header, `ActivityCard` list) | `itinerary_screen.dart`, `activity_card.dart` | **Working** *(Note: `duration` badge and verified street address are not populated by backend schema)* |
| 10 | **Activity Notes & Delete Activity** | `ItineraryScreen` → tap any `ActivityCard` or its **`⋮`** icon → `SlotEditorSheet` → **Personal Notes** + **Save Notes**, or **Delete Activity** | Frontend local Hive CE (`trip_provider.dart`, `slot_editor_sheet.dart`) | **Working** *(Note: activity drag-reordering is not implemented; day distance chip is not recalculated after delete)* |
| 11 | **AI Single-Slot Regeneration** | `ItineraryScreen` → tap `ActivityCard` / **`⋮`** → `SlotEditorSheet` → optional preference field → **Regenerate Slot** | `POST /api/v1/itinerary/regenerate-slot` (`itinerary.py`, `ai_engine.py`, `geocoding_service.py`) | **Working** *(Verified live `200 OK` in `28.33s`)* |
| 12 | **Interactive OpenStreetMap View (Pins, Route Polyline, Day Filter, Pin Card)** | `ItineraryScreen` → top-right AppBar **Map icon** (`Open Map View`) → `MapScreen` (Day filter chips, numbered markers, daily polyline, tap pin for bottom card) | Frontend `flutter_map` + OSM tiles (`map_screen.dart`) using coordinates from `geocoding_service.py` | **Working** |
| 13 | **External Maps Turn-by-Turn Handoff** | `MapScreen` → tap numbered pin → **Navigate** button; OR `ItineraryScreen` → tap verified activity → `SlotEditorSheet` → **Navigate in Maps** | Frontend `url_launcher` (`map_launcher.dart` → Google Maps on Android/Web, Apple Maps on iOS/macOS) | **Working** |
| 14 | **Destination Weather Forecast** | `ItineraryScreen` → top-right AppBar **Backpack icon** (`Weather & Packing`) → bottom sheet → `WeatherCard` (with **Refresh weather** icon) | `GET /api/v1/weather` (`weather.py`, `weather_service.py` via Open-Meteo) | **Working** *(Note: fetches `days: trip.durationDays` starting from today instead of aligning strictly to `trip.startDate..endDate`)* |
| 15 | **Editable Packing Checklist** | `ItineraryScreen` → top-right AppBar **Backpack icon** (`Weather & Packing`) → bottom sheet → `PackingChecklist` (toggle checkboxes, add custom item, remove item) | Frontend local Hive CE (`trip_provider.dart`, `packing_checklist.dart`, `storage_service.dart`) | **Working** |
| 16 | **Multi-Currency Expense Tracker & Budget Progress Bar** | `ItineraryScreen` → top-right AppBar **Wallet icon** (`Expense Tracker`) → `ExpenseScreen` → **+ Add Expense** FAB → `AddExpenseSheet` | Frontend `currency_service.dart` (Frankfurter ECB API + fallback rates) & Hive CE (`expense_provider.dart`) | **Working (with FX caveat)** *(Live Frankfurter ECB returns `EUR` & `GBP` only; `PKR` & `AED` fall back to static constants while UI still shows `"Live (Frankfurter ECB)"`)* |
| 17 | **Offline PDF Export, Print & WhatsApp Text Share** | `ItineraryScreen` → top-right AppBar **Share icon** (`Export & Share`) → bottom sheet (**Share Offline PDF**, **Print / Save PDF**, **Share Text Summary (WhatsApp)**) | Frontend-only (`export_service.dart` via `pdf`, `printing`, `share_plus`) | **Working** |
| 18 | **Saved Trips Offline Dashboard (Hive CE)** | `MainShell` bottom bar → **My Trips** tab → `SavedTripsScreen` (tap card to open offline, tap trash icon to delete) | Frontend local Hive CE (`storage_service.dart`, `saved_trips_screen.dart`) | **Working** *(Verified persistence across full browser reload)* |
| 19 | **Profile, Dark/Light Theme Toggle, Sign Out & Local Data Purge** | `MainShell` bottom bar → **Profile** tab → `ProfileScreen` (**Dark Mode** switch, **Exit Guest Mode / Sign Out**, **Purge All Local Data / Delete Account & Purge Data**) | Frontend `auth_provider.dart`, `storage_service.dart` (`purgeAllData()`) | **Working** *(Cloud account deletion requires Firebase config; Guest local purge verified live)* |

### Where the Map Screen Lives & Why Users Cannot See It Before Generating a Trip
- **Exact Navigation Path:**
  `WelcomeScreen` → **Explore as Guest** → `MainShell` (bottom navigation has only **3 tabs**: `My Trips`, `Create Trip`, `Profile`) → generate a trip (or tap an existing saved trip in `My Trips`) → `ItineraryScreen` → top-right AppBar **Map icon** (`Icons.map_outlined`, tooltip `"Open Map View"`) → `MapScreen`.
- **Why a user browsing `localhost:8080` before generating a trip cannot see the Map:**
  1. `MainShell` (`frontend/lib/screens/home/main_shell.dart:43-63`) has **no Map tab** in its bottom `NavigationBar`.
  2. `MapScreen` (`frontend/lib/screens/map/map_screen.dart:14-23`) requires `required this.trip` (`TripModel`) in its constructor and only renders verified activity coordinates belonging to a generated/saved trip.
  3. On a fresh browser session, `My Trips` is empty (`"No trips planned yet"`), so there is **zero visible Map entry point anywhere in the app** until the user completes a trip generation request and reaches `ItineraryScreen`.

---

## 2. Diagnosis of 504 Gateway Timeout on `POST /api/v1/itinerary/generate`

### Exact Timeout Values in Codebase
| Layer | File & Line | Setting | Exact Value |
|---|---|---|---|
| **Backend (OpenRouter)** | `backend/app/core/config.py:33` | `openrouter_model` | `"nvidia/nemotron-3.5-super-vl:free"` |
| **Backend (OpenRouter)** | `backend/app/core/config.py:36` | `openrouter_timeout_seconds` | **`60.0`** seconds (per attempt) |
| **Backend (OpenRouter)** | `backend/app/core/config.py:39` | `openrouter_max_retries` | **`1`** (up to 2 total attempts on malformed JSON) |
| **Backend (Nominatim)** | `backend/app/core/config.py:46-47` | `nominatim_min_interval_seconds` / `geocoding_timeout_seconds` | `1.05s` throttle / `10.0s` timeout per query (1–2 queries per activity + 1 for destination) |
| **Frontend (Dio)** | `frontend/lib/core/constants/api_constants.dart:36` | `connectTimeout` | **`15`** seconds (`Duration(seconds: 15)`) |
| **Frontend (Dio)** | `frontend/lib/core/constants/api_constants.dart:38` | `receiveTimeout` | **`90`** seconds (`Duration(seconds: 90)`) |
| **Frontend (Dio)** | `frontend/lib/services/api_service.dart:47-57` | `sendTimeout` | **Not set (`null`)** |

### Why 3-Day Trips (e.g., Naran Kaghan) Hit 504 Gateway Timeout
1. **Backend 504 (`AITimeoutError`):** The default model `nvidia/nemotron-3.5-super-vl:free` is a reasoning model (`reasoning: True` in OpenRouter's catalog). In our live uncached benchmark for a **3-day `"Naran Kaghan, Pakistan"`** trip (with `OPENROUTER_MAX_RETRIES=0`), it took **`68.87s` total** (~55–60s+ LLM inference + ~10–15s Nominatim geocoding). Whenever OpenRouter reasoning + JSON output crosses **`OPENROUTER_TIMEOUT_SECONDS=60.0`**, `asyncio.wait_for(...)` in `backend/app/services/ai_engine.py:170-175` raises `AITimeoutError` → **HTTP `504` (`AI_TIMEOUT`)**.
2. **Client-Side 504 (`DioExceptionType.receiveTimeout`):** Even if the LLM finishes in `55s`, a 3-day trip with 9 activities where 8 fail the first Nominatim query and fall back to a second query executes up to `1 + 9×2 = 19` Nominatim requests × `1.05s` = **~20–30s** of geocoding (plus up to another `60s` if a malformed JSON retry triggers). Total latency easily exceeds Flutter Dio's **`receiveTimeout = 90s`**, which `api_service.dart:190-198` ALSO maps to `ApiException(code: 'AI_TIMEOUT', statusCode: 504)`.

### Live OpenRouter Free Model Catalog & 3-Day Naran Kaghan Benchmark
Queried `GET https://openrouter.ai/api/v1/models` (`200 OK`): **6 free models** explicitly advertise `"structured_outputs": true` (`inclusionai/ling-3.2-flash:free`, `baidu/ernie-5.5-flash-preview:free`, `liquid/lfm-3-1.7b:free`, `particle-ai/particle-1:free`, `nvidia/nemotron-3.5-super-vl:free`, `openrouter/free`).

Live uncached benchmark on the exact same **3-day `"Naran Kaghan, Pakistan"`** request (`CACHE_BACKEND=memory`, `OPENROUTER_MAX_RETRIES=0`):

| Model | Configured Timeout | HTTP Status | Total Elapsed (LLM + Geocoding) | Days / Activities / Verified | Notes |
|---|---|---|---|---|---|
| **`baidu/ernie-5.5-flash-preview:free`** | `60s` | **`200 OK`** | **`36.23s`** | 3 days / 8 acts / 1 verified | **Fastest verified free structured-output model (~1.9× faster than Nemotron)** |
| `liquid/lfm-3-1.7b:free` | `60s` | `200 OK` | `47.70s` | 3 days / 6 acts / 1 verified | Slower than ERNIE Flash, fewer activities |
| `nvidia/nemotron-3.5-super-vl:free` *(current default)* | `120s` | `200 OK` | **`68.87s`** | 3 days / 9 acts / 1 verified | **Crosses 60s threshold easily → causes 504 at `60s`** |
| `inclusionai/ling-3.2-flash:free` | `60s` | `503` | `1.12s` | — | Returned `AI_RATE_LIMITED` (upstream free quota busy) |

### Recommended `backend/.env` Updates (Do Not Commit `.env`)
Update these lines in `backend/.env` and restart uvicorn:

**Option A (Recommended — faster free model + safe timeout for 3–7 day trips):**
```dotenv
OPENROUTER_MODEL=baidu/ernie-5.5-flash-preview:free
OPENROUTER_TIMEOUT_SECONDS=120
```

**Option B (Keep `nvidia/nemotron-3.5-super-vl:free`, raise timeout to prevent 504):**
```dotenv
OPENROUTER_MODEL=nvidia/nemotron-3.5-super-vl:free
OPENROUTER_TIMEOUT_SECONDS=120
```

> **Note for Frontend:** If `OPENROUTER_TIMEOUT_SECONDS` is increased to `120`, `ApiConstants.receiveTimeout` in `frontend/lib/core/constants/api_constants.dart:38` (currently `90s`) should also be raised (e.g., to `Duration(seconds: 150)`) when you next update frontend code so Dio does not time out client-side on 5–7 day cold trips.

---

## 3. Feature-by-Feature Automated & Live Test Pass/Fail Matrix

| Test Suite / Feature Check | Result | Exact Metrics / Observed Output |
|---|---|---|
| **Backend Unit & API Tests** (`pytest --cov=app --cov-fail-under=85`) | **PASS** | **79 passed, 2 skipped, 0 failed** in `5.43s`; **95.17% total coverage** (931 stmts, 45 miss; gate ≥ 85%). Skipped: 2 live-marked tests (`test_live_nominatim_precision_baltit_fort`, `test_generate_itinerary_live_openrouter`). |
| **Frontend Unit & Widget Tests** (`flutter test -r expanded`) | **PASS** | **38 passed, 1 skipped, 0 failed** in `22s`. Skipped: 1 live-gated backend test (`live_backend_e2e_test.dart`). |
| **3a. Live Health Check** (`GET /api/v1/health`) | **PASS** | `200 OK`, `{"status":"ok","environment":"development"}`; security headers `X-Content-Type-Options: nosniff`, `X-Frame-Options: DENY`, `Referrer-Policy: no-referrer`. |
| **3b. Live Itinerary Generation + Cache MISS → HIT** (`POST /api/v1/itinerary/generate`) | **PASS** | Fresh 2-day `Murree, Pakistan`: `200 OK`, `X-Cache: MISS` in **`51.81s`** → identical request: `200 OK`, `X-Cache: HIT` in **`12.8ms`**. |
| **3c. Live Single Slot Regeneration** (`POST /api/v1/itinerary/regenerate-slot`) | **PASS** | `200 OK` in **`28.33s`** (`Visit Rawal Lake (Lake View Park)` for Islamabad; earlier Lahore check returned verified `Visit Shalimar Gardens (Shalamar Gardens)` in `12.39s`). |
| **3d. Live Geocoding & Coordinate Accuracy (OSM Nominatim)** | **PARTIAL / PASS** | Islamabad 2-day: **`3/6` verified**, **`3/3` inside Islamabad bbox** (`Daman-e-Koh 33.7393,73.0556`, `Monal Restaurant 33.6691,73.0778`, `Savour Foods 33.6136,72.9960`); Murree 2-day: **`3/6` verified**; Naran Kaghan 3-day: **`1/9` verified** (remote mountain valley POIs + `"Arrive at"` / parenthetical title noise reduce hit rate). |
| **3e. Live Weather Forecast** (`GET /api/v1/weather`) | **PASS** | `200 OK` in `1.13s`, returned `3` daily Open-Meteo forecasts for Islamabad (`33.6844, 73.0479`). |
| **3f. Frontend E2E — Onboarding & Guest Auth** (Headless Chrome `390×844@2x`) | **PASS** | `FE_1_ONBOARDING_GUEST=PASS` |
| **3f. Frontend E2E — Trip Creation & Itinerary View** | **PASS** | `FE_2_TRIP_CREATION_ITINERARY=PASS` (Lahore 2-day trip rendered in `ItineraryScreen`) |
| **3f. Frontend E2E — Map View + Day Filter + Pin Card + Navigate Launcher** | **PASS** | `FE_3_MAP_FILTER_PIN_NAVIGATE=PASS` (`osm_tiles_200=5`, `tile_err=0`, Day filter chip switched, pin tapped, `Navigate` button verified) |
| **3f. Frontend E2E — Weather & Packing Checklist** | **PASS** | `FE_4_WEATHER_PACKING=PASS` (forecast + checklist rendered and toggled) |
| **3f. Frontend E2E — Expense Tracker + Multi-Currency Conversion** | **PASS** | `FE_5_EXPENSE_CURRENCY=PASS` (`10 EUR` expense converted & saved; note Frankfurter supports `EUR`/`GBP` live, falls back for `PKR`/`AED`) |
| **3f. Frontend E2E — PDF Export & Share Sheet** | **PASS** | `FE_6_PDF_EXPORT_SHARE=PASS` (`Share Offline PDF`, `Print / Save PDF`, `Share Text Summary` verified) |
| **3f. Frontend E2E — Saved Trips & Hive Offline Persistence Across Reload** | **PASS** | `FE_7_SAVED_TRIPS_HIVE_RELOAD=PASS` (trip survived full `Page.reload()`, `console_errors=0`, `js_exceptions=0`) |
| **Temporary Server Cleanup** | **PASS** | `port_8000_open=False`, `port_8080_open=False` after script exit |

---

## 4. Key Gaps & Missing UX Entry Points Identified

1. **Map Screen Undiscoverable Before Generating a Trip:** No top-level Map tab or Explore Map entry point exists in `MainShell` — users only see the Map icon inside `ItineraryScreen` after creating/opening a trip.
2. **504 Timeout on 3+ Day Cold Trips with Default Model:** `nvidia/nemotron-3.5-super-vl:free` took `68.87s` on a 3-day Naran Kaghan trip, exceeding `OPENROUTER_TIMEOUT_SECONDS=60.0`; switching to `baidu/ernie-5.5-flash-preview:free` (`36.23s`) and raising `OPENROUTER_TIMEOUT_SECONDS=120` resolves it.
3. **Low Nominatim Geocoding Hit Rate on Arrival/Departure & Parenthetical Titles:** `"Arrive at ..."`, `"Depart from ..."`, and `"(Alias)"` titles return `verified: false` (`null` coordinates) — only `1/9` pins verified on Naran Kaghan and `3/6` on Islamabad/Murree.
4. **Firebase Auth & Crashlytics Config-Dependent:** `google-services.json`, `GoogleService-Info.plist`, and `firebase_options.dart` are not yet linked, so Email/Google/Apple sign-in cannot be tested live (Guest Mode works fully).
5. **Frankfurter FX Misleading Label for `PKR`/`AED`:** Frankfurter ECB returns live rates for `EUR` and `GBP` only; `PKR` (`278.5`) and `AED` (`3.673`) use static fallback constants while the UI still prints `"Exchange rates: Live (Frankfurter ECB)"`.
6. **PRD Items Not Yet Implemented:** Destination autocomplete (`MFR-04`), activity drag-reordering (`MFR-07`), backend `duration` & verified address fields (`MFR-06`), and weather date-window alignment to `trip.startDate..endDate`.
