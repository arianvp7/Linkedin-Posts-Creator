# LinkedIn Agent — AI-Powered Post Generation System
A fully autonomous, research-driven LinkedIn content pipeline. Competitor scraping, trend analysis, post writing, and image generation — orchestrated through Gemini AI, Apify, and a local dashboard you run with one command.

---

## Overview

This repository is a self-contained content engine for LinkedIn. Rather than writing posts from scratch or guessing what performs, every workflow in this system is research-first — scraping real competitor data, grounding analysis with live Google Search, and producing publish-ready posts calibrated to what's actually working in your space.

The system handles:

- Competitor LinkedIn profile scraping and engagement analysis
- Trend research with Gemini + Google Search grounding
- Post writing across 6 formats with profile-aware tone
- Realistic AI-generated images (scene and billboard styles)
- A clean local dashboard for copy, download, and deploy

Everything is profile-governed at runtime — tone, audience, content pillars, and voice are all loaded from your saved settings before any content is produced.

---

## System Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│                      python tools/run.py                         │
│                    (Entry Point — localhost:3000)                 │
└──────────────┬──────────────────────────────┬───────────────────┘
               │                              │
    ┌──────────▼──────────┐       ┌───────────▼──────────┐
    │     research.py      │       │      writer.py        │
    │   Research Agent     │       │    Writing Agent      │
    │                      │       │                       │
    │  • Apify scraping    │       │  • 6 post formats     │
    │  • Engagement sort   │       │  • Profile-aware tone │
    │  • Gemini grounding  │       │  • Scheduling logic   │
    │  • Google Search     │       │  • Rationale + notes  │
    └──────────┬───────────┘       └───────────────────────┘
               │
    ┌──────────▼──────────────────────────────────────────┐
    │                    images.py                         │
    │               Image Generation Agent                 │
    │                                                      │
    │  Gemini 2.5 Flash Image  →  Imagen 4  →  PIL         │
    │  Scene templates (6)     │  Sign templates (6)       │
    │  Alternating styles per post                         │
    └──────────────────────────────────────────────────────┘
               │
    ┌──────────▼──────────────────────────────────────────┐
    │              server.py + app.py                      │
    │                Dashboard Layer                       │
    │                                                      │
    │  GET /          → Full dashboard HTML                │
    │  POST /api/generate  → Starts pipeline thread        │
    │  GET /api/status     → Live step polling             │
    │  GET /api/results    → Research + posts + images     │
    │  GET /images/{file}  → Serve generated PNGs          │
    └──────────────────────────────────────────────────────┘
```

---

## What's Been Built

### Pipeline Steps

| Step | Module | What it does |
|------|--------|-------------|
| 1 — Research | `research.py` | Scrapes competitor profiles via Apify, sorts by engagement, runs Gemini grounding with Google Search |
| 2 — Write | `writer.py` | Generates posts using profile context, research brief, and trend analysis |
| 3 — Images | `images.py` | Generates a realistic photo per post — alternates scene and billboard styles |
| 4 — Serve | `server.py` + `app.py` | Renders results in the dashboard with copy and download buttons |

### Post Formats

| Format | Description |
|--------|-------------|
| `story` | Personal narrative, humanises the creator |
| `listicle` | Structured list, scannable and shareable |
| `hot_take` | Contrarian opinion, drives comments |
| `case_study` | Data-backed result, builds authority |
| `carousel_outline` | Slide-by-slide structure for carousels |
| `how_to` | Step-by-step educational content |

### Image Styles

| Style | Templates |
|-------|-----------|
| Scene (even posts) | Parking ticket, coffee napkin, sticky note, receipt, cork board, park bench |
| Sign (odd posts) | Times Square billboard, London bus stop, highway billboard, neon sign, movie marquee, cafe chalkboard |

---

## Tools

### `research.py`
Scrapes competitor LinkedIn profiles via the Apify `supreme_coder/linkedin-profile-scraper` actor. Polls until the run succeeds, extracts posts, sorts by engagement score (`likes + comments × 3`). Then calls Gemini with Google Search grounding to produce a structured research brief: top hooks, best formats, trending topics, tone insights, and key takeaways. Falls back gracefully when no competitor URLs are provided.

### `writer.py`
Generates LinkedIn posts using the research brief, user profile, and topic. Supports 5 tone presets (`thought_leader`, `casual_expert`, `educational`, `corporate`, `motivational`) or a custom tone string. Each post includes day, time, format, hook, body, CTA, hashtags, rationale, and competitor note. Uses a model cascade with retry logic — tries `gemini-1.5-flash` → `gemini-2.5-flash` → `gemini-2.0-flash` → `gemini-1.5-flash-8b` on quota/overload errors.

### `images.py`
Generates a 1200×627 PNG per post. Tries Gemini image models (`gemini-2.5-flash-image`, `gemini-3.1-flash-image-preview`) then Imagen 4 (`imagen-4.0-fast-generate-001`, `imagen-4.0-generate-001`). Falls back to a PIL-rendered gradient image with the hook text when all API methods hit quota — images are always produced regardless of API availability.

### `server.py`
Pure Python `http.server` — no Flask, no frameworks. Runs the pipeline in a background thread so the frontend can poll `/api/status` live. Serves generated PNGs directly from `output/images/`. Path traversal protection on all file routes.

### `app.py`
Single function `build_app_html()` returning the full dashboard as an inline HTML string. Notion-style design: zinc palette, system font stack, white background. Settings open as an inline card. Post cards show image, badges, hook, expandable body, character count, rationale, and action buttons. Profile saved to `localStorage` — persists across sessions.

### `run.py`
Entry point. Adds project root to `sys.path`, ensures output directories exist, auto-opens the browser, starts the server on port 3000 (or `$PORT`).

---

## Workspace Structure

```
linkedin-agent/
├── .env                        # GEMINI_API_KEY, APIFY_API_KEY
├── .env.example                # Key template
├── .gitignore
├── requirements.txt            # google-genai, httpx, python-dotenv, Pillow, pyyaml
│
├── tools/
│   ├── __init__.py
│   ├── research.py             # Apify scraping + Gemini grounding
│   ├── writer.py               # Post generation (model cascade + retry)
│   ├── images.py               # Image generation (API + PIL fallback)
│   ├── server.py               # Local HTTP server — 5 routes
│   ├── app.py                  # Dashboard HTML (inline CSS + JS)
│   └── run.py                  # Entry point — starts server + opens browser
│
└── output/
    ├── research_brief.json     # Competitor data + trends analysis
    ├── posts.json              # Generated post objects
    ├── images_manifest.json    # Image filename list
    └── images/
        └── post_1_monday.png   # Generated PNGs (1200×627)
```

---

## How to Run

```bash
cd linkedin-agent
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt

# Add your keys to .env
cp .env.example .env

python3 tools/run.py
# Opens automatically at http://localhost:3000
```

---

## API Keys

Both go in `.env` at the project root:

```
GEMINI_API_KEY=your-google-ai-studio-key
APIFY_API_KEY=your-apify-key
```

Get them at:
- Gemini: https://ai.google.dev/
- Apify: https://apify.com/

---

## Key Design Decisions

**Research before writing.** Every generation starts with live data — competitor engagement scores and Google-grounded trend analysis. Posts are calibrated to what's actually working, not what sounds good in isolation.

**Profile is runtime context.** Name, role, industry, audience, tone, and content pillars are never hardcoded. They're loaded from `localStorage` at generate time, making the system immediately usable for any creator on any topic.

**Model cascade on failure.** All Gemini calls use a waterfall: preferred model → fallback models → clear error. Quota exhaustion on one model doesn't kill the pipeline. The system retries, degrades gracefully, and tells you exactly what failed.

**Images always ship.** API image generation is attempted across all available models. If all fail (quota, availability, plan tier), PIL renders a clean gradient image with the hook text. The post card always has an image attached.

**No framework dependency.** The server is Python's built-in `http.server`. The dashboard is a single HTML string. No Flask, no React, no build step. One command starts everything.

---

## Tech Stack

| Layer | Technology |
|-------|-----------|
| AI — Text | Gemini 2.5 Flash / 2.0 Flash / 1.5 Flash (Google AI Studio) |
| AI — Images | Gemini 2.5 Flash Image · Imagen 4 · PIL fallback |
| AI — Grounding | Google Search via Gemini `types.Tool(google_search=...)` |
| Scraping | Apify `supreme_coder/linkedin-profile-scraper` |
| HTTP Client | httpx |
| Image Processing | Pillow |
| Server | Python `http.server` (stdlib) |
| Frontend | HTML5 · CSS3 · Vanilla JS · localStorage |
| Version Control | Git / GitHub |

---

## About

Built for LinkedIn creators who want to move faster than the algorithm. Research-first, profile-aware, and ready to deploy — from topic to post in under 3 minutes.
