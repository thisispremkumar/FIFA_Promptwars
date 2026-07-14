# ⚽ StadiumIQ — GenAI Stadium Intelligence Platform
### FIFA World Cup 2026

<div align="center">

![StadiumIQ Banner](https://img.shields.io/badge/FIFA_World_Cup_2026-GenAI_Platform-003DA5?style=for-the-badge&logo=data:image/svg+xml;base64,PHN2ZyB4bWxucz0iaHR0cDovL3d3dy53My5vcmcvMjAwMC9zdmciIHZpZXdCb3g9IjAgMCAxMDAgMTAwIj48dGV4dCB5PSIuOWVtIiBmb250LXNpemU9IjkwIj7imL08L3RleHQ+PC9zdmc+)
![Python](https://img.shields.io/badge/Python-3.11+-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Gemini](https://img.shields.io/badge/Google_Ggemini-2.0-flash-4285F4?style=for-the-badge&logo=google&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

**An AI-powered stadium operations platform that transforms the FIFA World Cup 2026 experience for fans, organizers, venue staff, and accessibility users.**

</div>

---

## 🎯 Chosen Vertical

**Multi-Persona Operational Intelligence + Multilingual Fan Assistance**

StadiumIQ addresses **four simultaneous user personas** — giving each the exact intelligence they need in real time:

| Persona | Core Need Served |
|---|---|
| ⚽ **Fan** | Navigation, food, transport, match info |
| 📊 **Organizer** | Crowd management, operational alerts, staffing |
| 👷 **Staff / Volunteer** | Emergency protocols, quick reference, contact info |
| ♿ **Accessibility User** | Inclusive routing, elevators, companion services |

---

## 🤖 How the Solution Works

### Architecture Overview

```
┌─────────────────────────────────────────────────┐
│              Web Frontend (SPA)                  │
│   HTML5 + Vanilla CSS + Vanilla JS               │
│   • Persona Switcher (4 roles)                   │
│   • Multilingual AI Chat (any language)          │
│   • Real-time Crowd Heatmap                      │
│   • Smart Navigation Panel                       │
│   • Sustainability Dashboard                     │
│   • Emergency Broadcast Modal                    │
└──────────────────┬──────────────────────────────┘
                   │ REST API (JSON)
┌──────────────────▼──────────────────────────────┐
│           FastAPI Backend (Python)               │
│                                                  │
│  POST /api/chat         → Gemini 1.5 Flash       │
│  GET  /api/crowd        → Simulated IoT data     │
│  GET  /api/crowd/recommendation → AI analysis    │
│  POST /api/navigate     → AI routing logic       │
│  POST /api/translate    → Gemini translation     │
│  GET  /api/sustainability → Green metrics        │
│  GET  /api/health       → System status          │
└──────────────────┬──────────────────────────────┘
                   │ Google AI SDK
┌──────────────────▼──────────────────────────────┐
│          Google Gemini 1.5 Flash                 │
│  • Persona-specific system prompts               │
│  • Multi-turn conversation memory               │
│  • Automatic language detection & response       │
│  • Crowd data analysis                           │
│  • Emergency message translation                │
└─────────────────────────────────────────────────┘
```

### Key AI Features

#### 1. 🤖 Persona-Aware AI Chat (Gemini 1.5 Flash)
Each persona gets a **tailored system prompt** that shapes the AI's knowledge, tone, and response format:
- **Fan**: Enthusiastic, scannable, emoji-rich — optimized for mobile in a noisy stadium
- **Organizer**: Professional, data-driven, bullet-point format with priority levels
- **Staff**: Direct, fast, numbered emergency steps with radio channel info
- **Accessibility**: Compassionate, thorough, always offers alternatives to stairs

#### 2. 🗺️ Smart Stadium Navigation
- AI-driven gate recommendation based on seat/section number
- Accessibility-aware routing (elevator/ramp alternatives when toggled)
- Step-by-step turn-by-turn directions within the stadium
- Estimated walk times

#### 3. 📊 Real-Time Crowd Intelligence Dashboard
- 11 stadium zones monitored (gates, seating, concourses, fan zone)
- Realistic simulation with match-phase patterns (pre-match surge, half-time concourse spike, post-match exodus)
- Color-coded density (green → yellow → orange → red)
- Automatic operational alerts generated for critical zones
- AI-generated management recommendations refreshed every 20 seconds

#### 4. 🌐 Multilingual AI Assistance
- The chat auto-detects the user's language and responds in the **same language**
- Emergency broadcast tool translates alerts into 15 languages via Gemini
- Supports: Spanish, French, Portuguese, Arabic, German, Italian, Japanese, Korean, Chinese, Dutch, Russian, Hindi, Turkish, Polish, Swedish

#### 5. ♻️ Sustainability Tracker
- Real-time energy (renewable %), waste (recycling rate), water conservation, and transport metrics
- FIFA 2030 Green Goal progress bar

#### 6. 🚨 Emergency Broadcast System
- One-click modal for drafting emergency alerts
- Gemini translates messages into selected languages
- Simulates PA system broadcast to all stadium zones

---

## 🛠️ Tech Stack

| Layer | Technology | Purpose |
|---|---|---|
| AI | Google Gemini 1.5 Flash | Chat, translation, crowd analysis |
| Backend | Python 3.11 + FastAPI | REST API, business logic |
| Server | Uvicorn | ASGI server |
| Validation | Pydantic v2 | Request/response schemas |
| Frontend | HTML5 + Vanilla CSS + Vanilla JS | SPA, no frameworks |
| Design | Glassmorphism + CSS Custom Properties | Premium dark UI |
| Testing | Pytest + HTTPX TestClient | 40+ automated tests |

---

## 📁 Project Structure

```
FIFA/
├── backend/
│   ├── __init__.py          # Package marker
│   ├── main.py              # FastAPI application (7 endpoints)
│   ├── gemini_service.py    # Gemini API integration + demo mode
│   ├── crowd_simulator.py   # Realistic crowd density simulation
│   ├── prompts.py           # Persona-specific system prompts
│   └── requirements.txt     # Python dependencies
│
├── frontend/
│   ├── index.html           # Single-page app (semantic HTML5 + ARIA)
│   ├── style.css            # Premium glassmorphism design system
│   └── app.js               # All frontend logic (no frameworks)
│
├── tests/
│   ├── __init__.py
│   └── test_api.py          # 40+ test cases for all endpoints
│
├── .env.example             # Environment variable template
├── .gitignore
└── README.md
```

---

## 🚀 Quick Start

### Prerequisites
- Python 3.11+
- A Google Gemini API key ([get one free here](https://aistudio.google.com/app/apikey))
- Git

### 1. Clone the Repository

```bash
git clone https://github.com/YOUR_USERNAME/FIFA.git
cd FIFA
```

### 2. Set Up Python Environment

```bash
# Create virtual environment
python -m venv venv

# Activate (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Activate (macOS/Linux)
source venv/bin/activate

# Install dependencies
pip install -r backend/requirements.txt
```

### 3. Configure Environment Variables

```bash
# Copy the template
copy .env.example .env        # Windows
cp .env.example .env          # macOS/Linux

# Edit .env and add your Gemini API key
# GEMINI_API_KEY=your_key_here
```

> **No API key?** The app runs in **Demo Mode** automatically with pre-generated AI responses. All features are fully functional and demonstrable without a key.

### 4. Start the Backend

```bash
python -m uvicorn backend.main:app --reload --host 0.0.0.0 --port 8000
```

You should see:
```
INFO:     Started server process
INFO:     Application startup complete.
INFO:     Uvicorn running on http://0.0.0.0:8000
```

### 5. Open the Frontend

Open `frontend/index.html` directly in your browser:
- **Windows**: Double-click `frontend/index.html` or drag it into Chrome/Edge
- **VS Code**: Right-click → Open with Live Server
- **Python**: `python -m http.server 3000` inside `frontend/`

### 6. Interactive API Docs

Visit [http://localhost:8000/docs](http://localhost:8000/docs) for the Swagger UI.

---

## 🧪 Running Tests

```bash
# From the project root (with venv activated)
python -m pytest tests/ -v

# With coverage report
python -m pytest tests/ -v --tb=short

# Run a specific test class
python -m pytest tests/test_api.py::TestCrowdEndpoint -v
```

**Test Coverage**: 40+ tests across:
- All 7 API endpoints
- Edge cases (invalid persona, empty message, unsupported language)
- Internal modules (prompts, crowd simulator)
- Data integrity (density bounds, occupancy limits, status enums)

---

## 🌍 API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/api/health` | System health check |
| `POST` | `/api/chat` | AI chat (persona-aware, multilingual) |
| `GET` | `/api/crowd` | Live crowd density for 11 zones |
| `GET` | `/api/crowd/recommendation` | AI operational recommendation |
| `POST` | `/api/navigate` | Step-by-step stadium navigation |
| `POST` | `/api/translate` | Translate alert to target language |
| `GET` | `/api/sustainability` | Match-day green metrics |

### Example: Chat Request

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{
    "message": "Where is the nearest restroom?",
    "persona": "fan",
    "history": []
  }'
```

### Example: Navigation Request

```bash
curl -X POST http://localhost:8000/api/navigate \
  -H "Content-Type: application/json" \
  -d '{
    "from_location": "Gate A",
    "to_location": "Section 214, Row G",
    "accessibility": false
  }'
```

### Example: Translation Request

```bash
curl -X POST http://localhost:8000/api/translate \
  -H "Content-Type: application/json" \
  -d '{
    "text": "Please proceed to the nearest exit.",
    "target_language": "Spanish"
  }'
```

---

## ♿ Accessibility

StadiumIQ is built with accessibility-first design:
- Full **ARIA labels** on all interactive elements
- **Role attributes** (navigation, main, dialog, log, tabpanel, etc.)
- **Keyboard navigation** throughout the interface
- `aria-live` regions for real-time updates (crowd data, chat, alerts)
- **Accessibility persona** with dedicated inclusive routing
- High-contrast color palette with sufficient contrast ratios
- Focus-visible states on all interactive elements

---

## 🔐 Security

- No user credentials stored
- API key loaded from `.env` (never committed — in `.gitignore`)
- CORS configured with explicit origins (wildcard only for hackathon evaluation)
- Input validation with Pydantic schemas (min/max length, enum validation)
- Global exception handler prevents stack trace leakage
- No external CDN dependencies in production HTML

---

## 💡 Assumptions

1. **Crowd data** is simulated — in production, this would connect to real IoT sensors, turnstile APIs, or computer-vision crowd counting systems
2. **Navigation** uses structured gate-to-section mapping — production would integrate with indoor positioning systems (e.g., Bluetooth beacons, Wi-Fi triangulation)
3. **Broadcast** is simulated — production would integrate with PA system APIs and push notification services
4. **Stadium capacity** figures are based on publicly available 2026 World Cup venue data
5. The **3-hour match cycle** simulation uses wall-clock time modulo 10,800 seconds for demonstration purposes
6. The frontend polls the backend — production would use WebSockets for true real-time streaming

---

## 🏆 Evaluation Criteria Alignment

| Criterion | Implementation |
|---|---|
| **Code Quality** | Modular structure, docstrings, type hints, consistent naming |
| **Security** | Env vars, input validation, no exposed secrets |
| **Efficiency** | Singleton Gemini service, polling intervals tuned, lean CSS |
| **Testing** | 40+ pytest cases, edge cases, mock-based (no API key required) |
| **Accessibility** | ARIA labels, roles, keyboard nav, high contrast, a11y persona |
| **GenAI Integration** | Gemini 1.5 Flash for chat, translation, crowd analysis |
| **Real-World Usability** | 4 distinct personas, demo mode, mobile-responsive |

---

## 📄 License

MIT License — see [LICENSE](LICENSE) for details.

---

<div align="center">
Made with ⚽ for FIFA World Cup 2026
</div>
