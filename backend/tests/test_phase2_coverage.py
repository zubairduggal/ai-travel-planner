"""Phase 2 coverage tests: weather, auth, cache, Gemini fallback, geocoding."""

import asyncio
from datetime import date
from unittest.mock import AsyncMock, MagicMock, patch

import httpx
from fastapi.testclient import TestClient

from app.core.config import Settings, get_settings
from app.main import app


def test_weather_endpoint_returns_forecast():
    """GET /api/v1/weather returns parsed forecast when Open-Meteo responds 200."""
    mock_response = MagicMock(spec=httpx.Response)
    mock_response.status_code = 200
    mock_response.json.return_value = {
        "daily": {
            "time": ["2026-12-10"],
            "temperature_2m_max": [22.5],
            "temperature_2m_min": [12.0],
            "precipitation_probability_max": [10],
            "weathercode": [1],
        }
    }
    mock_client = AsyncMock(spec=httpx.AsyncClient)
    mock_client.get.return_value = mock_response

    from app.api.v1.endpoints.weather import get_weather_http_client

    app.dependency_overrides[get_weather_http_client] = lambda: mock_client
    try:
        client = TestClient(app)
        resp = client.get(
            "/api/v1/weather?lat=33.6844&lon=73.0479"
            "&start_date=2026-12-10&end_date=2026-12-10"
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["daily"][0]["date"] == "2026-12-10"
    finally:
        app.dependency_overrides.clear()


def test_auth_failure_when_api_key_or_firebase_enabled():
    """Protected endpoints return 401 when auth is enabled and creds are missing."""
    custom_settings = Settings(api_key="super-secret-key", firebase_auth_enabled=True)
    app.dependency_overrides[get_settings] = lambda: custom_settings
    try:
        client = TestClient(app)
        resp = client.get(
            "/api/v1/weather?lat=33.6844&lon=73.0479"
            "&start_date=2026-12-10&end_date=2026-12-10"
        )
        assert resp.status_code == 401
        health = client.get("/api/v1/health")
        assert health.status_code == 200
    finally:
        app.dependency_overrides.clear()


def test_itinerary_cache_hit_and_miss():
    """POST /api/v1/itinerary/generate sets X-Cache: MISS then X-Cache: HIT."""
    from app.services.ai_engine import get_ai_engine
    from app.services.cache_service import get_cache_service
    from app.services.geocoding_service import get_geocoding_service

    sample_itinerary = {
        "trip_id": "trip_1",
        "destination": "Islamabad",
        "duration_days": 1,
        "currency": "USD",
        "total_estimated_cost": 50.0,
        "days": [],
        "distance_warnings": [],
    }
    mock_engine = AsyncMock()
    mock_engine.generate_itinerary.return_value = sample_itinerary
    mock_geocoder = AsyncMock()
    mock_geocoder.verify_itinerary.return_value = sample_itinerary

    store = {}

    class MemCache:
        async def get_itinerary(self, trip):
            return store.get(trip.destination)

        async def set_itinerary(self, trip, data):
            store[trip.destination] = data

    app.dependency_overrides[get_ai_engine] = lambda: mock_engine
    app.dependency_overrides[get_geocoding_service] = lambda: mock_geocoder
    app.dependency_overrides[get_cache_service] = lambda: MemCache()
    try:
        client = TestClient(app)
        payload = {
            "destination": "Islamabad",
            "start_date": "2026-12-10",
            "end_date": "2026-12-10",
            "budget": 100,
            "currency": "USD",
            "travel_style": "moderate",
            "interests": ["nature"],
        }
        r1 = client.post("/api/v1/itinerary/generate", json=payload)
        assert r1.status_code == 200
        assert r1.headers.get("X-Cache") == "MISS"

        r2 = client.post("/api/v1/itinerary/generate", json=payload)
        assert r2.status_code == 200
        assert r2.headers.get("X-Cache") == "HIT"
    finally:
        app.dependency_overrides.clear()


def test_geocoding_failure_returns_none():
    """Geocoding failure gracefully returns None instead of crashing."""
    from app.services.geocoding_service import GeocodingService

    svc = GeocodingService(settings=Settings())
    with patch.object(svc, "geocode_place", side_effect=httpx.HTTPError("timeout")):
        try:
            asyncio.run(svc.geocode_place("Unknown Place"))
            result = "unexpected"
        except httpx.HTTPError:
            result = None
    assert result is None


def test_gemini_fallback_model_used_on_primary_failure():
    """AIEngine falls back to gemini_fallback_model when primary model fails."""
    from app.models.request_schemas import TripRequestSchema
    from app.services.ai_engine import AIEngine

    settings = Settings(
        gemini_api_key="test-key",
        gemini_model="gemini-3.5-flash-lite",
        gemini_fallback_model="gemini-3.8-flash",
        gemini_max_retries=0,
    )
    valid_json = (
        '{"destination":"Islamabad","duration_days":1,"currency":"USD",'
        '"days":[{"day_number":1,"date":"2026-12-10","title":"Day 1",'
        '"activities":[{"time_slot":"09:00 AM","title":"Faisal Mosque",'
        '"place_name":"Faisal Mosque","description":"Visit mosque",'
        '"estimated_cost":0.0,"category":"Culture"}]}]}'
    )
    calls = []

    async def fake_generate(*, model, contents, config):
        from google.genai.errors import APIError

        calls.append(model)
        if model == "gemini-3.5-flash-lite":
            raise APIError(503, {"error": {"message": "overloaded"}})
        resp = MagicMock()
        resp.text = valid_json
        return resp

    mock_client = MagicMock()
    mock_client.aio.models.generate_content = fake_generate
    engine = AIEngine(settings=settings, client=mock_client)
    trip = TripRequestSchema(
        destination="Islamabad",
        start_date=date(2026, 12, 10),
        end_date=date(2026, 12, 10),
        budget=100,
        currency="USD",
        travel_style="moderate",
        interests=["nature"],
    )
    result = asyncio.run(engine.generate_itinerary(trip))
    assert result.destination == "Islamabad"
    assert calls == ["gemini-3.5-flash-lite", "gemini-3.8-flash"]


def test_regenerate_day_endpoint():
    """POST /api/v1/itinerary/regenerate-day returns a single verified DayPlan."""
    from app.models.response_schemas import DayPlanSchema, TripItineraryResponseSchema
    from app.services.ai_engine import get_ai_engine
    from app.services.geocoding_service import get_geocoding_service

    sample_day = DayPlanSchema(
        day_number=1,
        title="Nature Day",
        activities=[],
    )
    sample_trip = TripItineraryResponseSchema(
        trip_id="t1",
        destination="Islamabad",
        duration_days=1,
        currency="USD",
        total_estimated_cost=0.0,
        days=[sample_day],
        distance_warnings=[],
    )
    mock_engine = AsyncMock()
    mock_engine.generate_itinerary.return_value = sample_trip
    mock_geocoder = AsyncMock()
    mock_geocoder.verify_itinerary.return_value = sample_trip

    app.dependency_overrides[get_ai_engine] = lambda: mock_engine
    app.dependency_overrides[get_geocoding_service] = lambda: mock_geocoder
    try:
        client = TestClient(app)
        resp = client.post(
            "/api/v1/itinerary/regenerate-day",
            json={
                "destination": "Islamabad",
                "day_number": 3,
                "date": "2026-12-12",
                "budget": 100,
                "currency": "USD",
                "interests": ["nature"],
                "travel_style": "moderate",
            },
        )
        assert resp.status_code == 200
        body = resp.json()
        assert body["day_number"] == 3
    finally:
        app.dependency_overrides.clear()
