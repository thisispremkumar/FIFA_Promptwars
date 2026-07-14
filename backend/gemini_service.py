"""
StadiumIQ — Gemini AI Service
==============================
Handles all interactions with the Google Gemini API.
Supports conversation history, persona-specific prompts,
and automatic fallback to demo mode when no API key is set.
"""

import os
import logging
from typing import List, Dict, Optional

try:
    import google.generativeai as genai
    _GENAI_AVAILABLE = True
except ImportError:
    genai = None
    _GENAI_AVAILABLE = False

logger = logging.getLogger(__name__)

# ---------------------------------------------------------------------------
# Demo-mode responses (used when GEMINI_API_KEY is not set or DEMO_MODE=true)
# ---------------------------------------------------------------------------
DEMO_RESPONSES: Dict[str, Dict[str, str]] = {
    "fan": {
        "default": (
            "⚽ Welcome to FIFA World Cup 2026! I'm StadiumIQ, your personal match-day assistant.\n\n"
            "I can help you with:\n"
            "• 🗺️ **Finding your seat** — tell me your section/row/seat number\n"
            "• 🌭 **Food & drinks** — nearest concessions and specialty vendors\n"
            "• 🚇 **Getting here** — metro, rideshare, parking options\n"
            "• 🚻 **Facilities** — restrooms, ATMs, first aid\n"
            "• 🛍️ **Merchandise** — official FIFA store locations\n\n"
            "What can I help you with today? ⚽"
        ),
        "seat": (
            "🎟️ **Seat Navigation**\n\n"
            "For **Section 214, Row G, Seat 12**:\n\n"
            "1. Enter through **Gate C (East Entrance)**\n"
            "2. Take the escalator to **Level 2**\n"
            "3. Follow signs for **Sections 200–220**\n"
            "4. Your section is on the **right side**, aisle 7\n\n"
            "⏱️ Estimated walk time from main entrance: **4 minutes**\n"
            "♿ Accessibility note: Elevator available at Gate C, Level 2"
        ),
        "food": (
            "🌮 **Food & Beverages Near You**\n\n"
            "**Level 1 — Concourse A:**\n"
            "• FIFA Grill — Burgers, hot dogs, nachos\n"
            "• World Flavors — Mexican, Brazilian, Italian bites\n"
            "• Craft Beer Bar — 8 local draft beers\n\n"
            "**Level 2 — Concourse B:**\n"
            "• Express Lane — Quick snacks & drinks\n"
            "• Green Goal Café — Vegan & vegetarian options 🌱\n\n"
            "💡 Tip: Longest queues are at half-time (minutes 43–47). Order early or late!"
        ),
        "transport": (
            "🚇 **Getting to/from the Stadium**\n\n"
            "**Metro:** Line 2 (Blue) — Stadium Stop. Runs every 8 min on match days.\n"
            "**Shuttle:** Free FIFA shuttles from Downtown Hub every 15 min (3hrs pre/post-match)\n"
            "**Rideshare:** Designated pickup zones at Gates B & D\n"
            "**Parking:** Lot A (North) still has spaces. $45 per vehicle.\n\n"
            "⚡ **Recommended:** Metro — fastest option, avoids traffic!"
        ),
    },
    "organizer": {
        "default": (
            "📊 **StadiumIQ Operations Console — Active**\n\n"
            "Current situation report:\n"
            "• **Overall occupancy:** 73% (approaching peak)\n"
            "• **Critical zones:** None currently\n"
            "• **Match phase:** Pre-match (T-45 minutes)\n\n"
            "**Recommended actions (next 30 min):**\n"
            "1. 🔴 **HIGH** — Open all 8 turnstile lanes at Gate A (current queue: ~2,400 people)\n"
            "2. 🟡 **MEDIUM** — Deploy 4 additional stewards to Concourse Level 1\n"
            "3. 🟢 **LOW** — Alert concession vendors: peak demand in ~20 minutes\n\n"
            "What operational area do you need intelligence on?"
        ),
    },
    "staff": {
        "default": (
            "👷 **Staff Quick Reference — StadiumIQ**\n\n"
            "**Your zone:** Gate A — North Entrance\n"
            "**Radio channel:** Ch. 3 (Operations)\n\n"
            "**Emergency contacts:**\n"
            "• Medical: Ch. 1 / ext. 5111\n"
            "• Security: Ch. 2 / ext. 5222\n"
            "• Operations: Ch. 3 / ext. 5333\n"
            "• Supervisor: ext. 5000\n\n"
            "**Quick actions I can help with:**\n"
            "• Lost child protocol\n"
            "• Medical emergency steps\n"
            "• Prohibited items list\n"
            "• Nearest equipment (AED, first aid)\n\n"
            "What do you need right now?"
        ),
    },
    "accessibility": {
        "default": (
            "♿ **Welcome! I'm here to make your experience seamless.**\n\n"
            "I can assist with:\n"
            "• **Wheelchair-accessible routes** to your seat\n"
            "• **Elevator locations** on every level\n"
            "• **Companion seating** arrangements\n"
            "• **Quiet/sensory-friendly zones**\n"
            "• **Hearing loop** service points\n"
            "• **In-seat service** requests\n"
            "• **Accessible restrooms** (every level)\n"
            "• **Guide dog** relief areas\n\n"
            "Please tell me your needs and your seat/section, and I'll guide you step by step. 💙"
        ),
    },
}

def _get_demo_response(persona: str, message: str) -> str:
    """Return a contextual demo response based on keywords in the message."""
    msg_lower = message.lower()
    persona_demos = DEMO_RESPONSES.get(persona, DEMO_RESPONSES["fan"])

    if any(k in msg_lower for k in ["seat", "section", "find", "where", "gate", "entrance"]):
        return persona_demos.get("seat", persona_demos.get("default", ""))
    elif any(k in msg_lower for k in ["food", "eat", "drink", "beer", "snack", "burger", "vegan"]):
        return persona_demos.get("food", persona_demos.get("default", ""))
    elif any(k in msg_lower for k in ["transport", "metro", "bus", "parking", "ride", "uber", "taxi", "train"]):
        return persona_demos.get("transport", persona_demos.get("default", ""))
    else:
        return persona_demos.get("default", "I'm StadiumIQ, your FIFA World Cup 2026 assistant. How can I help?")


# ---------------------------------------------------------------------------
# Gemini service class
# ---------------------------------------------------------------------------
class GeminiService:
    """
    Wrapper around the Google Gemini generative AI SDK.
    Falls back to demo mode if the API key is unavailable.
    """

    def __init__(self):
        self.api_key = os.getenv("GEMINI_API_KEY", "")
        self.demo_mode = os.getenv("DEMO_MODE", "false").lower() == "true"
        self.model = None
        self._initialized = False

        if not self.demo_mode and self.api_key and self.api_key != "your_gemini_api_key_here":
            self._initialize_gemini()
        else:
            logger.info("StadiumIQ running in DEMO MODE (no Gemini API key)")
            self.demo_mode = True

    def _initialize_gemini(self) -> None:
        """Initialize the Gemini SDK."""
        if not _GENAI_AVAILABLE:
            logger.error("google-generativeai package not installed. Falling back to demo mode.")
            self.demo_mode = True
            return

        try:
            genai.configure(api_key=self.api_key)
            self.model_name = "gemini-2.0-flash"
            self._genai = genai
            self._initialized = True
            logger.info(f"Gemini initialized with model: {self.model_name}")
        except Exception as e:
            logger.error(f"Failed to initialize Gemini: {e}. Falling back to demo mode.")
            self.demo_mode = True

            self.demo_mode = True

    def chat(
        self,
        message: str,
        persona: str,
        history: Optional[List[Dict]] = None,
        system_prompt: Optional[str] = None,
    ) -> Dict:
        """
        Send a message to Gemini and return the AI response.

        Args:
            message: The user's message text.
            persona: One of 'fan', 'organizer', 'staff', 'accessibility'.
            history: List of previous messages [{role, content}].
            system_prompt: The persona-specific system instruction.

        Returns:
            Dict with 'response' (str) and 'demo_mode' (bool).
        """
        if self.demo_mode or not self._initialized:
            return {
                "response": _get_demo_response(persona, message),
                "demo_mode": True,
                "model": "demo",
            }

        try:
            # Build Gemini chat history format
            gemini_history = []
            if history:
                for turn in history[:-1]:  # Exclude the latest user message
                    role = "user" if turn.get("role") == "user" else "model"
                    gemini_history.append({
                        "role": role,
                        "parts": [turn.get("content", "")],
                    })

            # Create a chat session with system instruction
            model = self._genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction=system_prompt,
            )
            chat_session = model.start_chat(history=gemini_history)

            # Send the message
            response = chat_session.send_message(message)
            response_text = response.text

            return {
                "response": response_text,
                "demo_mode": False,
                "model": self.model_name,
            }

        except Exception as e:
            logger.error(f"Gemini API error: {e}")
            return {
                "response": (
                    "I'm experiencing a brief technical issue. Please try again in a moment. "
                    f"(Error: {type(e).__name__})"
                ),
                "demo_mode": False,
                "model": "error",
                "error": str(e),
            }

    def generate_crowd_recommendation(self, crowd_data: Dict) -> str:
        """
        Generate AI-powered operational recommendation from crowd data.
        Used by the organizer dashboard.
        """
        if self.demo_mode or not self._initialized:
            critical = crowd_data.get("critical_zones", [])
            overall = crowd_data.get("overall_density_pct", "N/A")
            phase = crowd_data.get("match_phase", "Unknown")

            if critical:
                return (
                    f"🔴 **URGENT — {len(critical)} critical zone(s) detected**\n\n"
                    f"Zones at critical density: {', '.join(critical)}\n\n"
                    "**Immediate actions:**\n"
                    "1. Dispatch crowd control staff to critical zones\n"
                    "2. Broadcast wayfinding messages via PA system\n"
                    "3. Open overflow gates if available\n"
                    "4. Alert sector supervisors via radio Ch. 2"
                )
            return (
                f"✅ **Operational Status: Normal**\n\n"
                f"Overall occupancy: **{overall}** | Phase: **{phase}**\n\n"
                "All zones within acceptable limits. Continue standard operations.\n"
                "**Pre-emptive recommendations:**\n"
                "• Monitor Gate A — trending upward\n"
                "• Concourses may surge at half-time\n"
                "• Ensure exit lanes are staffed 20 min before final whistle"
            )

        try:
            prompt = (
                f"You are a FIFA World Cup 2026 operations expert. "
                f"Analyze this crowd data and give a 3-5 bullet operational recommendation:\n\n"
                f"Overall density: {crowd_data.get('overall_density_pct')}\n"
                f"Match phase: {crowd_data.get('match_phase')}\n"
                f"Critical zones: {crowd_data.get('critical_zones', [])}\n"
                f"Zone details: {crowd_data.get('zones', [])}\n\n"
                "Be concise, specific, and prioritize safety. Use emoji bullets."
            )
            model = self._genai.GenerativeModel(
                model_name=self.model_name,
                system_instruction="You are a stadium operations expert for FIFA World Cup 2026.",
            )
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Crowd recommendation error: {e}")
            return "Unable to generate AI recommendation at this time. Please review zone data manually."

    def translate_alert(self, alert_text: str, target_language: str) -> str:
        """Translate an emergency alert into the target language."""
        if self.demo_mode or not self._initialized:
            translations = {
                "Spanish": f"[ES] {alert_text}",
                "French": f"[FR] {alert_text}",
                "Portuguese": f"[PT] {alert_text}",
                "Arabic": f"[AR] {alert_text}",
                "German": f"[DE] {alert_text}",
            }
            return translations.get(target_language, alert_text)

        try:
            prompt = (
                f"Translate this stadium alert EXACTLY into {target_language}. "
                f"Keep it concise and clear:\n\n{alert_text}"
            )
            model = self._genai.GenerativeModel(model_name=self.model_name)
            response = model.generate_content(prompt)
            return response.text
        except Exception as e:
            logger.error(f"Translation error: {e}")
            return alert_text


# Singleton instance
_service: Optional[GeminiService] = None

def get_gemini_service() -> GeminiService:
    """Return the singleton GeminiService instance."""
    global _service
    if _service is None:
        _service = GeminiService()
    return _service
