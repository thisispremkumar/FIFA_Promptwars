"""
StadiumIQ — API Test Suite
============================
Tests all FastAPI endpoints using pytest + httpx TestClient.
Mocks Gemini service to run without an API key.
"""

import json
import pytest
from unittest.mock import patch, MagicMock
from fastapi.testclient import TestClient

# We patch the Gemini service BEFORE importing the app
# so it uses mock responses throughout all tests
MOCK_CHAT_RESPONSE = {
    "response": "Welcome to StadiumIQ! How can I help you today?",
    "demo_mode": True,
    "model": "demo",
}

MOCK_RECO = "✅ All zones normal. Monitor Gate A as it approaches 70% capacity."


@pytest.fixture(scope="module")
def client():
    """Create a FastAPI TestClient with mocked Gemini service."""
    with patch("backend.gemini_service.GeminiService._initialize_gemini", return_value=None):
        with patch.dict("os.environ", {"DEMO_MODE": "true", "GEMINI_API_KEY": ""}):
            from backend.main import app
            with TestClient(app) as c:
                yield c


# -----------------------------------------------------------------------
# Health Check
# -----------------------------------------------------------------------
class TestHealthCheck:
    def test_health_returns_200(self, client):
        response = client.get("/api/health")
        assert response.status_code == 200

    def test_health_contains_service_name(self, client):
        data = response = client.get("/api/health").json()
        assert data["service"] == "StadiumIQ"

    def test_health_contains_version(self, client):
        data = client.get("/api/health").json()
        assert "version" in data

    def test_health_contains_timestamp(self, client):
        data = client.get("/api/health").json()
        assert "timestamp" in data

    def test_health_contains_ai_mode(self, client):
        data = client.get("/api/health").json()
        assert "ai_mode" in data


# -----------------------------------------------------------------------
# Chat Endpoint
# -----------------------------------------------------------------------
class TestChatEndpoint:
    def test_chat_fan_persona(self, client):
        payload = {
            "message": "Where is the nearest restroom?",
            "persona": "fan",
            "history": [],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "response" in data
        assert len(data["response"]) > 0
        assert data["persona"] == "fan"

    def test_chat_organizer_persona(self, client):
        payload = {
            "message": "What is the current crowd density situation?",
            "persona": "organizer",
            "history": [],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert data["persona"] == "organizer"

    def test_chat_staff_persona(self, client):
        payload = {
            "message": "Lost child protocol steps?",
            "persona": "staff",
            "history": [],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200

    def test_chat_accessibility_persona(self, client):
        payload = {
            "message": "Wheelchair route to Section 108?",
            "persona": "accessibility",
            "history": [],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200

    def test_chat_invalid_persona_returns_400(self, client):
        payload = {
            "message": "Hello",
            "persona": "alien",
            "history": [],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 400

    def test_chat_empty_message_returns_422(self, client):
        payload = {"message": "", "persona": "fan", "history": []}
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 422

    def test_chat_with_history(self, client):
        payload = {
            "message": "What about the food options?",
            "persona": "fan",
            "history": [
                {"role": "user", "content": "Where is Gate A?"},
                {"role": "assistant", "content": "Gate A is at the North entrance."},
            ],
        }
        response = client.post("/api/chat", json=payload)
        assert response.status_code == 200

    def test_chat_response_contains_demo_mode_field(self, client):
        payload = {"message": "Hello", "persona": "fan", "history": []}
        data = client.post("/api/chat", json=payload).json()
        assert "demo_mode" in data

    def test_chat_response_contains_timestamp(self, client):
        payload = {"message": "Hello", "persona": "fan", "history": []}
        data = client.post("/api/chat", json=payload).json()
        assert "timestamp" in data


# -----------------------------------------------------------------------
# Crowd Data Endpoint
# -----------------------------------------------------------------------
class TestCrowdEndpoint:
    def test_crowd_returns_200(self, client):
        response = client.get("/api/crowd")
        assert response.status_code == 200

    def test_crowd_contains_zones(self, client):
        data = client.get("/api/crowd").json()
        assert "zones" in data
        assert len(data["zones"]) > 0

    def test_crowd_zone_has_required_fields(self, client):
        data = client.get("/api/crowd").json()
        zone = data["zones"][0]
        required = ["id", "name", "density", "density_pct", "status", "color", "occupancy", "capacity"]
        for field in required:
            assert field in zone, f"Zone missing field: {field}"

    def test_crowd_overall_density_is_normalized(self, client):
        data = client.get("/api/crowd").json()
        assert 0.0 <= data["overall_density"] <= 1.0

    def test_crowd_contains_match_phase(self, client):
        data = client.get("/api/crowd").json()
        assert "match_phase" in data
        assert data["match_phase"] in ["Pre-Match", "In Play", "Half-Time", "Post-Match"]

    def test_crowd_contains_alerts(self, client):
        data = client.get("/api/crowd").json()
        assert "alerts" in data
        assert isinstance(data["alerts"], list)

    def test_crowd_contains_timestamp(self, client):
        data = client.get("/api/crowd").json()
        assert "timestamp" in data

    def test_crowd_recommendation_returns_200(self, client):
        response = client.get("/api/crowd/recommendation")
        assert response.status_code == 200

    def test_crowd_recommendation_contains_text(self, client):
        data = client.get("/api/crowd/recommendation").json()
        assert "recommendation" in data
        assert len(data["recommendation"]) > 10


# -----------------------------------------------------------------------
# Navigation Endpoint
# -----------------------------------------------------------------------
class TestNavigationEndpoint:
    def test_navigate_basic(self, client):
        payload = {
            "from_location": "Gate A",
            "to_location": "Section 214, Row G",
            "accessibility": False,
        }
        response = client.post("/api/navigate", json=payload)
        assert response.status_code == 200

    def test_navigate_returns_steps(self, client):
        payload = {
            "from_location": "Gate A",
            "to_location": "Section 114, Row B",
            "accessibility": False,
        }
        data = client.post("/api/navigate", json=payload).json()
        assert "directions" in data
        assert "steps" in data["directions"]
        assert len(data["directions"]["steps"]) > 0

    def test_navigate_accessibility_route(self, client):
        payload = {
            "from_location": "Metro Exit South",
            "to_location": "Section 108, Row A",
            "accessibility": True,
        }
        data = client.post("/api/navigate", json=payload).json()
        steps_text = " ".join(data["directions"]["steps"])
        assert "accessible" in steps_text.lower() or "elevator" in steps_text.lower() or "ramp" in steps_text.lower()

    def test_navigate_returns_estimated_time(self, client):
        payload = {
            "from_location": "Gate B",
            "to_location": "Section 230",
            "accessibility": False,
        }
        data = client.post("/api/navigate", json=payload).json()
        assert "estimated_time" in data["directions"]

    def test_navigate_returns_recommended_gate(self, client):
        payload = {
            "from_location": "Parking Lot A",
            "to_location": "Section 115",
            "accessibility": False,
        }
        data = client.post("/api/navigate", json=payload).json()
        assert "recommended_gate" in data["directions"]


# -----------------------------------------------------------------------
# Translation Endpoint
# -----------------------------------------------------------------------
class TestTranslationEndpoint:
    def test_translate_to_spanish(self, client):
        payload = {
            "text": "Please proceed to the nearest exit.",
            "target_language": "Spanish",
        }
        response = client.post("/api/translate", json=payload)
        assert response.status_code == 200
        data = response.json()
        assert "translated" in data
        assert len(data["translated"]) > 0

    def test_translate_preserves_original(self, client):
        payload = {
            "text": "Emergency alert test message.",
            "target_language": "French",
        }
        data = client.post("/api/translate", json=payload).json()
        assert data["original"] == "Emergency alert test message."

    def test_translate_unsupported_language_returns_400(self, client):
        payload = {
            "text": "Hello",
            "target_language": "Klingon",
        }
        response = client.post("/api/translate", json=payload)
        assert response.status_code == 400

    def test_translate_contains_timestamp(self, client):
        payload = {
            "text": "Test message",
            "target_language": "German",
        }
        data = client.post("/api/translate", json=payload).json()
        assert "timestamp" in data


# -----------------------------------------------------------------------
# Sustainability Endpoint
# -----------------------------------------------------------------------
class TestSustainabilityEndpoint:
    def test_sustainability_returns_200(self, client):
        response = client.get("/api/sustainability")
        assert response.status_code == 200

    def test_sustainability_contains_energy(self, client):
        data = client.get("/api/sustainability").json()
        assert "energy" in data
        assert "renewable_pct" in data["energy"]

    def test_sustainability_contains_waste(self, client):
        data = client.get("/api/sustainability").json()
        assert "waste" in data
        assert "recycling_rate_pct" in data["waste"]

    def test_sustainability_contains_water(self, client):
        data = client.get("/api/sustainability").json()
        assert "water" in data

    def test_sustainability_contains_transport(self, client):
        data = client.get("/api/sustainability").json()
        assert "transport" in data

    def test_sustainability_progress_is_valid_pct(self, client):
        data = client.get("/api/sustainability").json()
        pct = data["goal_2030_progress_pct"]
        assert 0 <= pct <= 100


# -----------------------------------------------------------------------
# Prompts module
# -----------------------------------------------------------------------
class TestPrompts:
    def test_get_fan_prompt(self):
        from backend.prompts import get_system_prompt
        prompt = get_system_prompt("fan")
        assert "fan" in prompt.lower() or "FIFA" in prompt

    def test_get_organizer_prompt(self):
        from backend.prompts import get_system_prompt
        prompt = get_system_prompt("organizer")
        assert len(prompt) > 100

    def test_unknown_persona_returns_fan_prompt(self):
        from backend.prompts import get_system_prompt
        prompt = get_system_prompt("unknown_persona")
        fan_prompt = get_system_prompt("fan")
        assert prompt == fan_prompt

    def test_all_personas_have_unique_prompts(self):
        from backend.prompts import get_system_prompt
        prompts = [get_system_prompt(p) for p in ["fan", "organizer", "staff", "accessibility"]]
        assert len(set(prompts)) == 4


# -----------------------------------------------------------------------
# Crowd Simulator module
# -----------------------------------------------------------------------
class TestCrowdSimulator:
    def test_get_crowd_data_structure(self):
        from backend.crowd_simulator import get_crowd_data
        data = get_crowd_data()
        assert "zones" in data
        assert "overall_density" in data
        assert "match_phase" in data

    def test_all_11_zones_present(self):
        from backend.crowd_simulator import get_crowd_data
        data = get_crowd_data()
        assert len(data["zones"]) == 11

    def test_density_values_normalized(self):
        from backend.crowd_simulator import get_crowd_data
        data = get_crowd_data()
        for zone in data["zones"]:
            assert 0.0 <= zone["density"] <= 1.0, f"Density out of range for {zone['name']}"

    def test_occupancy_within_capacity(self):
        from backend.crowd_simulator import get_crowd_data
        data = get_crowd_data()
        for zone in data["zones"]:
            assert zone["occupancy"] <= zone["capacity"], f"Occupancy exceeds capacity for {zone['name']}"

    def test_status_values_valid(self):
        from backend.crowd_simulator import get_crowd_data
        valid_statuses = {"CRITICAL", "HIGH", "MODERATE", "LOW", "EMPTY"}
        data = get_crowd_data()
        for zone in data["zones"]:
            assert zone["status"] in valid_statuses
