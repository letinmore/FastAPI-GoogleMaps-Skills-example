# Geo + Prompt Agent API

A small FastAPI service built as a base for a custom AI agent, plus a custom
**Agent Skill** (`.github/skills/api-workflow-guard/SKILL.md`) that governs
how an agent must call and interpret this API.

Built for an AI-for-programming course assignment: FastAPI backend +
standards-compliant Agent Skill.

## What it does

- **`POST /prompt/analyze`** — analyzes a piece of text: word/char/sentence
  counts, a 0–10 complexity heuristic, and quality flags (`too_short`,
  `no_punctuation`, `repetitive`, etc.).
- **`POST /geo/lookup`** — resolves a human address to latitude, longitude,
  and altitude, using the Google Maps Geocoding API + Elevation API.
- **`POST /geo/contains`** — geofence check: given a place (name/address, e.g.
  a mall or stadium) and a point (lat/lng, e.g. a person's or vehicle's GPS
  fix), returns whether the point is inside the place. Uses the Places API
  to get the place's bounding box by default; pass `radius_meters` to switch
  to a straight-line distance check instead.
- **`POST /prompt/geo-enrich`** — does both in a single call, returning a
  combined report. This is the endpoint the agent skill tells the agent to
  prefer whenever a request involves both text and a location.

## Project structure

```
geo-prompt-agent-api/
├── app/
│   ├── main.py              # FastAPI app + router registration
│   ├── config.py            # Settings loaded from .env
│   ├── routers/              # HTTP layer (thin — no business logic)
│   │   ├── geo.py
│   │   └── prompt.py
│   ├── services/              # Business logic, framework-agnostic
│   │   ├── maps_service.py    # Google Maps Geocoding + Elevation calls
│   │   └── prompt_service.py  # Text analysis heuristics
│   └── models/
│       └── schemas.py         # Pydantic request/response models
├── .github/
│   └── skills/
│       └── api-workflow-guard/
│           └── SKILL.md       # The custom Agent Skill
├── requirements.txt
├── .env.example
└── .gitignore
```

Routes, logic, and configuration are deliberately separated: routers only
handle HTTP concerns and call into `services/`, which contain the actual
logic and have no FastAPI imports at all — they could be reused or unit
tested independently of the web layer.

## Setup

1. **Clone and enter the repo**
   ```bash
   git clone <your-repo-url>
   cd geo-prompt-agent-api
   ```

2. **Create a virtual environment**
   ```bash
   python -m venv venv
   # Windows:
   venv\Scripts\activate
   # macOS/Linux:
   source venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

4. **Configure your API key**
   ```bash
   cp .env.example .env
   ```
   Edit `.env` and paste your existing Google Maps API key (the one from
   your AppScript project — just make sure the **Geocoding API**, **Elevation
   API**, and **Places API** are all enabled for it in Google Cloud Console).

5. **Run the server**
   ```bash
   uvicorn app.main:app --reload
   ```

6. **Try it** — open `http://127.0.0.1:8000/docs` for interactive Swagger UI,
   or use curl:
   ```bash
   curl -X POST http://127.0.0.1:8000/prompt/geo-enrich \
     -H "Content-Type: application/json" \
     -d '{"text": "Our product helps teams ship faster.", "address": "San Salvador, El Salvador"}'
   ```

   Geofence check (is this GPS point inside a named place?):
   ```bash
   curl -X POST http://127.0.0.1:8000/geo/contains \
     -H "Content-Type: application/json" \
     -d '{"place": "Multiplaza Mall, San Salvador", "point": {"latitude": 13.6929, "longitude": -89.2182}}'
   ```

## The Agent Skill

See [`.github/skills/api-workflow-guard/SKILL.md`](.github/skills/api-workflow-guard/SKILL.md)
for the full skill definition. In short, it makes an AI agent using this API:

1. Validate inputs before calling any endpoint.
2. Prefer `/prompt/geo-enrich` over two separate calls when a request needs
   both text analysis and geolocation.
3. Degrade gracefully (never crash the whole answer) if the Google Maps API
   fails or elevation is unavailable.
4. Never leak the API key, even in error messages.
5. Always present results in a fixed report format.

To demo the skill's effect: try asking an agent (with and without the skill
loaded) to analyze a pitch *and* look up a city in one request. Without the
skill it will likely make two separate calls and format the answer
inconsistently; with the skill it should make one `/prompt/geo-enrich` call
and return the fixed report format every time.

## Notes on AI-assisted development

This project was scaffolded with AI assistance and then reviewed manually:
endpoint contracts, error handling (especially the Elevation API graceful
fallback), and the skill's rules were checked against the assignment
requirements before committing.
