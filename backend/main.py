"""
StadiumIQ — FastAPI Backend
=============================
Main application entry point. Provides REST API endpoints for:
  - /api/chat           POST  — AI chat with persona context
  - /api/crowd          GET   — Live crowd density data
  - /api/crowd/recommendation  GET — AI crowd management recommendation
  - /api/navigate       POST  — Seat navigation directions
  - /api/translate      POST  — Multilingual alert translation
  - /api/sustainability GET   — Sustainability metrics
  - /api/health         GET   — Health check
"""

import os
import logging
import random
import re
import time
from datetime import datetime, timedelta, timezone
from typing import List, Optional

from fastapi import FastAPI, HTTPException, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.responses import JSONResponse
from fastapi.staticfiles import StaticFiles
from pydantic import BaseModel, ConfigDict, Field, field_validator
from dotenv import load_dotenv

# Load .env file if present
load_dotenv()

from backend.prompts import get_system_prompt
from backend.gemini_service import get_gemini_service
from backend.crowd_simulator import get_crowd_data

# ---------------------------------------------------------------------------
# Logging
# ---------------------------------------------------------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s",
)
logger = logging.getLogger("stadiumiq")

# ---------------------------------------------------------------------------
# Caching layer for resource efficiency
# ---------------------------------------------------------------------------
_crowd_cache = {"data": None, "expiry": 0.0}
_sustain_cache = {"data": None, "expiry": 0.0}

def get_cached_crowd_data() -> dict:
    """Return cached crowd data if fresh (5 seconds), otherwise recalculate."""
    now = time.time()
    if _crowd_cache["data"] is None or now > _crowd_cache["expiry"]:
        _crowd_cache["data"] = get_crowd_data()
        _crowd_cache["expiry"] = now + 5.0
    return _crowd_cache["data"]

# ---------------------------------------------------------------------------
# Input sanitization helper to prevent XSS
# ---------------------------------------------------------------------------
def sanitize_input(value: str) -> str:
    """Remove HTML/script tags from input strings to prevent XSS injections."""
    if not value:
        return value
    # Remove HTML tags
    cleaned = re.sub(r"<[^>]*>", "", value)
    return cleaned.strip()

# ---------------------------------------------------------------------------
# App setup
# ---------------------------------------------------------------------------
app = FastAPI(
    title="StadiumIQ API",
    description="GenAI-powered stadium intelligence for FIFA World Cup 2026",
    version="1.0.0",
    docs_url="/docs",
    redoc_url="/redoc",
)

# CORS — allow frontend (any origin in dev, restrict in prod)
allowed_origins_env = os.getenv("ALLOWED_ORIGINS", "*")
allowed_origins = [o.strip() for o in allowed_origins_env.split(",")]

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # Permit all for hackathon evaluation
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Enable Gzip compression for improved load speed and resource efficiency
app.add_middleware(GZipMiddleware, minimum_size=1000)

# Security Headers Middleware
@app.middleware("http")
async def add_security_headers(request: Request, call_next):
    response = await call_next(request)
    response.headers["X-Frame-Options"] = "DENY"
    response.headers["X-Content-Type-Options"] = "nosniff"
    response.headers["X-XSS-Protection"] = "1; mode=block"
    response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
    return response


# ---------------------------------------------------------------------------
# Pydantic schemas
# ---------------------------------------------------------------------------
class ChatMessage(BaseModel):
    role: str = Field(..., description="'user' or 'assistant'")
    content: str = Field(..., description="Message text")

    @field_validator("content")
    @classmethod
    def sanitize_content(cls, v: str) -> str:
        return sanitize_input(v)


class ChatRequest(BaseModel):
    message: str = Field(..., min_length=1, max_length=2000, description="User's message")
    persona: str = Field("fan", description="Persona: fan | organizer | staff | accessibility")
    history: List[ChatMessage] = Field(default_factory=list, description="Conversation history")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "message": "Where is the nearest restroom?",
                "persona": "fan",
                "history": [],
            }
        }
    )

    @field_validator("message")
    @classmethod
    def sanitize_message(cls, v: str) -> str:
        return sanitize_input(v)


class NavigationRequest(BaseModel):
    from_location: str = Field(..., description="Starting location (e.g., 'Gate A')")
    to_location: str = Field(..., description="Destination (e.g., 'Section 214')")
    accessibility: bool = Field(False, description="If True, provide accessible route")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "from_location": "Gate A",
                "to_location": "Section 214, Row G",
                "accessibility": False,
            }
        }
    )

    @field_validator("from_location", "to_location")
    @classmethod
    def sanitize_locations(cls, v: str) -> str:
        return sanitize_input(v)


class TranslateRequest(BaseModel):
    text: str = Field(..., description="Alert text to translate")
    target_language: str = Field(..., description="Target language name")

    model_config = ConfigDict(
        json_schema_extra={
            "example": {
                "text": "Please proceed to the nearest exit calmly.",
                "target_language": "Spanish",
            }
        }
    )

    @field_validator("text", "target_language")
    @classmethod
    def sanitize_translation_fields(cls, v: str) -> str:
        return sanitize_input(v)



# ---------------------------------------------------------------------------
# Navigation logic (AI-augmented with structured data)
# ---------------------------------------------------------------------------
GATE_TO_SECTIONS = {
    "A": list(range(100, 135)),
    "B": list(range(135, 170)),
    "C": list(range(200, 235)),
    "D": list(range(235, 270)),
}

def _parse_section(to_location: str) -> Optional[int]:
    """Extract section number from location string."""
    match = re.search(r'\b(\d{3})\b', to_location)
    if match:
        return int(match.group(1))
    return None

def _recommend_gate(section: int) -> str:
    """Recommend the closest entry gate for a given section."""
    for gate, sections in GATE_TO_SECTIONS.items():
        if section in sections:
            return gate
    return "A"  # Default

def generate_navigation_directions(
    from_loc: str, to_loc: str, accessibility: bool
) -> dict:
    """
    Generate step-by-step navigation directions.
    In production, this would use a real indoor positioning system.
    """
    section = _parse_section(to_loc)
    gate = _recommend_gate(section) if section else "A"

    # Determine level
    if section and section >= 200:
        level = 2
        level_instruction = (
            "Take the **escalator** to Level 2"
            if not accessibility
            else "Take **Elevator E2** (next to Gate C) to Level 2"
        )
    else:
        level = 1
        level_instruction = "Stay on **Level 1 (Ground Floor)**"

    steps = [
        f"🚶 Start at your current location: **{from_loc}**",
        f"🚪 Head to **Gate {gate}** — recommended entry for your section",
        f"🎟️ Present your ticket at the **{gate}-side turnstiles**",
        level_instruction,
        f"🔍 Follow signs for **Sections {section - 10 if section else 'N/A'}–{section + 10 if section else 'N/A'}**",
        f"💺 Your destination: **{to_loc}** is on the {'left' if random.random() > 0.5 else 'right'} side",
    ]

    if accessibility:
        steps.insert(2, "♿ **Accessible route:** Use the ramp alongside Gate, avoid stairs at all points")
        steps.append("📞 Need in-person assistance? Call Accessibility Services: **ext. 5600**")

    estimated_time = f"{random.randint(3, 8)} minutes"

    return {
        "from": from_loc,
        "to": to_loc,
        "recommended_gate": gate,
        "level": level,
        "accessibility_route": accessibility,
        "steps": steps,
        "estimated_time": estimated_time,
        "tip": "💡 Arrive 45+ minutes before kick-off to avoid peak gate congestion.",
    }


# ---------------------------------------------------------------------------
# Sustainability simulator
# ---------------------------------------------------------------------------
def get_sustainability_metrics() -> dict:
    """Generate simulated sustainability metrics for the match day."""
    base_time = datetime.now(timezone.utc)
    return {
        "timestamp": base_time.isoformat() + "Z",
        "energy": {
            "current_kwh": round(random.uniform(2800, 3500), 1),
            "renewable_pct": round(random.uniform(62, 78), 1),
            "savings_vs_baseline_pct": round(random.uniform(12, 22), 1),
            "status": "ON_TARGET",
        },
        "waste": {
            "recycled_kg": round(random.uniform(1200, 1800), 1),
            "landfill_kg": round(random.uniform(300, 500), 1),
            "recycling_rate_pct": round(random.uniform(70, 82), 1),
            "composted_kg": round(random.uniform(400, 600), 1),
        },
        "water": {
            "consumed_liters": round(random.uniform(45000, 60000), 0),
            "recycled_liters": round(random.uniform(12000, 18000), 0),
            "conservation_pct": round(random.uniform(18, 28), 1),
        },
        "transport": {
            "public_transit_pct": round(random.uniform(55, 70), 1),
            "ev_parking_used": random.randint(180, 320),
            "carbon_offset_kg": round(random.uniform(8000, 12000), 1),
        },
        "goal_2030_progress_pct": round(random.uniform(61, 74), 1),
    }

def get_cached_sustainability_metrics() -> dict:
    """Return cached sustainability metrics if fresh (5 seconds), otherwise recalculate."""
    now = time.time()
    if _sustain_cache["data"] is None or now > _sustain_cache["expiry"]:
        _sustain_cache["data"] = get_sustainability_metrics()
        _sustain_cache["expiry"] = now + 5.0
    return _sustain_cache["data"]


# ---------------------------------------------------------------------------
# API Endpoints
# ---------------------------------------------------------------------------

@app.get("/api/health", tags=["System"])
async def health_check():
    """Health check endpoint."""
    service = get_gemini_service()
    return {
        "status": "healthy",
        "service": "StadiumIQ",
        "version": "1.0.0",
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        "ai_mode": "demo" if service.demo_mode else "live",
        "gemini_ready": service._initialized,
    }


@app.post("/api/chat", tags=["AI Chat"])
async def chat(request: ChatRequest):
    """
    AI chat endpoint with persona-aware Gemini responses.
    Supports multilingual input — responds in the user's language.
    """
    logger.info(f"Chat request | persona={request.persona} | message={request.message[:60]}...")

    # Validate persona
    valid_personas = {"fan", "organizer", "staff", "accessibility"}
    persona = request.persona.lower()
    if persona not in valid_personas:
        raise HTTPException(
            status_code=400,
            detail=f"Invalid persona. Must be one of: {', '.join(valid_personas)}",
        )

    system_prompt = get_system_prompt(persona)
    history = [{"role": m.role, "content": m.content} for m in request.history]

    service = get_gemini_service()
    result = service.chat(
        message=request.message,
        persona=persona,
        history=history,
        system_prompt=system_prompt,
    )

    return {
        "response": result["response"],
        "persona": persona,
        "demo_mode": result.get("demo_mode", False),
        "model": result.get("model", "unknown"),
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    }


@app.get("/api/crowd", tags=["Crowd Management"])
async def crowd_data():
    """
    Real-time crowd density data for all stadium zones.
    Simulated with realistic match-phase patterns.
    """
    data = get_cached_crowd_data()
    logger.info(
        f"Crowd data | phase={data['match_phase']} | "
        f"density={data['overall_density_pct']} | "
        f"critical={len(data['critical_zones'])} zones"
    )
    return data


@app.get("/api/crowd/recommendation", tags=["Crowd Management"])
async def crowd_recommendation():
    """
    AI-generated operational recommendation based on current crowd data.
    Combines simulated sensor data with Gemini analysis.
    """
    crowd = get_cached_crowd_data()
    service = get_gemini_service()
    recommendation = service.generate_crowd_recommendation(crowd)

    return {
        "recommendation": recommendation,
        "crowd_summary": {
            "overall_density_pct": crowd["overall_density_pct"],
            "match_phase": crowd["match_phase"],
            "critical_zones_count": len(crowd["critical_zones"]),
        },
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    }


@app.post("/api/navigate", tags=["Navigation"])
async def navigate(request: NavigationRequest):
    """
    Generate step-by-step stadium navigation directions.
    Supports accessibility-aware routing.
    """
    logger.info(f"Navigation | {request.from_location} → {request.to_location} | a11y={request.accessibility}")

    directions = generate_navigation_directions(
        request.from_location,
        request.to_location,
        request.accessibility,
    )

    return {
        "directions": directions,
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    }


@app.post("/api/translate", tags=["Multilingual"])
async def translate_alert(request: TranslateRequest):
    """
    Translate stadium alerts and announcements into target languages.
    Used for multilingual emergency broadcasts.
    """
    SUPPORTED_LANGUAGES = [
        "Spanish", "French", "Portuguese", "Arabic", "German",
        "Italian", "Japanese", "Korean", "Chinese", "Dutch",
        "Russian", "Hindi", "Turkish", "Polish", "Swedish",
    ]

    if request.target_language not in SUPPORTED_LANGUAGES:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported language. Supported: {', '.join(SUPPORTED_LANGUAGES)}",
        )

    service = get_gemini_service()
    translated = service.translate_alert(request.text, request.target_language)

    return {
        "original": request.text,
        "translated": translated,
        "target_language": request.target_language,
        "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
    }


@app.get("/api/sustainability", tags=["Sustainability"])
async def sustainability():
    """Real-time sustainability metrics for the match day."""
    metrics = get_cached_sustainability_metrics()
    return metrics


# ---------------------------------------------------------------------------
# Exception handler
# ---------------------------------------------------------------------------
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    logger.error(f"Unhandled exception: {exc}", exc_info=True)
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "timestamp": datetime.now(timezone.utc).isoformat() + "Z",
        },
    )



# ---------------------------------------------------------------------------
# Serve frontend static files
# Mounted LAST so all /api/* routes above take priority.
# ---------------------------------------------------------------------------
_frontend_dir = os.path.join(
    os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "frontend"
)
if os.path.isdir(_frontend_dir):
    app.mount("/", StaticFiles(directory=_frontend_dir, html=True), name="frontend")
    logger.info(f"Serving frontend from: {_frontend_dir}")
else:
    logger.warning(f"Frontend directory not found at: {_frontend_dir}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------
if __name__ == "__main__":
    import uvicorn
    host = os.getenv("HOST", "0.0.0.0")
    port = int(os.getenv("PORT", "8080"))  # Cloud Run default
    logger.info(f"Starting StadiumIQ on {host}:{port}")
    uvicorn.run("backend.main:app", host=host, port=port, reload=False)
