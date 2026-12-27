# AetherChat

<p align="center">
  <strong>Intelligent AI Assistant &mdash; calm, fast, and resilient by design.</strong>
</p>

<p align="center">
  <a href="https://aetherchat-beta.vercel.app"><img alt="Live Demo" src="https://img.shields.io/badge/Live%20Demo-aetherchat--beta.vercel.app-4f46d6?style=for-the-badge&logo=vercel&logoColor=white" /></a>
  <a href="https://github.com/Sohail-AI-Architect/fast-api-chatbot/actions/workflows/ci.yml"><img alt="CI" src="https://github.com/Sohail-AI-Architect/fast-api-chatbot/actions/workflows/ci.yml/badge.svg" /></a>
  <a href="LICENSE"><img alt="License: MIT" src="https://img.shields.io/badge/License-MIT-0f8f83.svg" /></a>
  <img alt="Next.js" src="https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white" />
  <img alt="FastAPI" src="https://img.shields.io/badge/FastAPI-0.115+-009688?logo=fastapi&logoColor=white" />
  <img alt="Groq" src="https://img.shields.io/badge/Groq-AI-F55036?logo=groq&logoColor=white" />
</p>

<p align="center">
  <a href="https://aetherchat-beta.vercel.app"><strong>Live App</strong></a> ·
  <a href="https://aetherchat-api.vercel.app/health"><strong>API Health</strong></a> ·
  <a href="https://aetherchat-api.vercel.app/docs"><strong>API Docs</strong></a> ·
  <a href="#quick-start"><strong>Quick Start</strong></a>
</p>

---

**AetherChat** is a full-stack AI chat product built with **Next.js** and **FastAPI**. It delivers a polished, calm-intelligence chat experience with real-time streaming replies, multi-provider AI routing, and graceful fallback behavior so the app stays useful even when a live provider is unavailable.

> **Live:** [aetherchat-beta.vercel.app](https://aetherchat-beta.vercel.app) &nbsp;|&nbsp; **API:** [aetherchat-api.vercel.app](https://aetherchat-api.vercel.app) &nbsp;|&nbsp; **Health:** [`/health`](https://aetherchat-api.vercel.app/health)

## Try the demo

Compare a streamed answer with the deterministic Smart Mode response. The API reference documents both response formats and the fallback behavior.

[Open the demo](https://aetherchat-beta.vercel.app) · [Inspect CI runs](https://github.com/Sohail-AI-Architect/fast-api-chatbot/actions)

## Overview

AetherChat is designed as a portfolio-grade, production-minded AI assistant: clean UX on the surface, defensive engineering underneath. The frontend streams assistant responses token-by-token through a same-origin Next.js proxy, while the FastAPI backend selects the best available AI provider and falls back safely when needed.

### Key Features

- **Calm-intelligence UI** — warm editorial visual system, responsive desktop/mobile layout, accessible contrast, keyboard-friendly composer, and smooth motion with reduced-motion support.
- **Real streaming chat** — assistant replies stream progressively with typing feedback, Markdown rendering, timestamps, quick prompts, and one-click New Chat reset.
- **Automatic Groq model fallback** — tries `llama-3.1-8b-instant` → `llama-3.3-70b-versatile` → `openai/gpt-oss-20b` (or a configured `GROQ_MODEL`) for resilient live responses.
- **Multi-provider AI routing** — Groq primary, Google Gemini secondary (`GEMINI_API_KEY`), with deterministic provider priority.
- **Smart Mode resilience** — when keys are missing or providers fail (quota, timeout, model access, network), AetherChat returns a helpful local fallback instead of a 500.
- **Safe diagnostics, zero secret leaks** — provider failures log only safe HTTP status/error type details; API keys are never logged, returned, or placed in URLs.
- **Validated API contracts** — Pydantic request validation, clear JSON/stream responses, health reporting with provider state.
- **Quality gates** — pytest backend suite, frontend lint/typecheck/build, and CI hygiene checks for secrets, artefacts, and line-ending/encoding rules.

## Architecture

```mermaid
flowchart LR
    U[User Browser] --> FE[Next.js App Router\nAetherChat UI]
    FE -->|POST /api/chat/stream\nsame-origin proxy| NX[Next.js Route Handlers]
    NX -->|BACKEND_API_URL| API[FastAPI Backend]

    API --> H[/GET /health\nstatus + provider/]
    API --> C[/POST /api/chat\nPOST /api/chat/stream/]

    C --> D{Provider selection}
    D -->|GROQ_API_KEY set| GQ[Groq API\nOpenAI-compatible chat completions]
    GQ -->|model fallback| GM[llama-3.1-8b-instant\n→ llama-3.3-70b-versatile\n→ openai/gpt-oss-20b]
    D -->|Groq unavailable/fails\nGEMINI_API_KEY set| GE[Google Gemini API]
    D -->|no provider / failure| SM[Smart Mode\nlocal graceful fallback]

    GM --> R[Streamed / JSON reply\nmode: ai | fallback]
    GE --> R
    SM --> R
    R --> FE
```

## Tech Stack

| Layer | Technologies |
|---|---|
| Frontend | Next.js 16 (App Router), React 19, TypeScript 5, Tailwind CSS 4, react-markdown, lucide-react |
| Backend | Python 3.11+, FastAPI, Pydantic v2, Uvicorn, requests, python-dotenv |
| AI Providers | Groq (OpenAI-compatible chat completions) primary; Google Gemini REST API secondary; Smart Mode local fallback |
| Deployment | Vercel (Next.js frontend + FastAPI Python backend) |
| Quality / CI | pytest, GitHub Actions (hygiene, backend tests, frontend lint/typecheck/build), custom hygiene script |

## Live Deployment

| Service | URL |
|---|---|
| Frontend (Live App) | https://aetherchat-beta.vercel.app |
| Backend API | https://aetherchat-api.vercel.app |
| Health Check | https://aetherchat-api.vercel.app/health |
| API Docs (Swagger) | https://aetherchat-api.vercel.app/docs |

<details>
<summary>Blank configuration checklist</summary>

Copy only the settings you need into local environment files. Keep credentials outside Git.

| Template | Variable | Local value |
| --- | --- | --- |
| [backend/.env.example](backend/.env.example) | `GROQ_API_KEY` | |
| [backend/.env.example](backend/.env.example) | `GEMINI_API_KEY` | |

</details>

## Quick Start

### Prerequisites

- Python 3.11+
- Node.js 20.9+ (Node 22 recommended)

### 1. Run the backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate

pip install -r requirements-dev.txt
cp .env.example .env   # optional: add GROQ_API_KEY or GEMINI_API_KEY; leave empty for Smart Mode
uvicorn app.main:app --reload --port 8000
```

Backend runs at `http://localhost:8000` (`/docs` for Swagger, `/health` for status).

### 2. Run the frontend

```bash
cd frontend
npm ci
npm run dev
```

Open http://localhost:3000. The frontend proxies chat requests server-side to `BACKEND_API_URL` (default `http://localhost:8000`).

## Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Default | Purpose |
|---|---:|---|---|
| `GROQ_API_KEY` | No | unset | Enables Groq live AI responses (primary provider). |
| `GROQ_MODEL` | No | `llama-3.1-8b-instant` | Preferred Groq model; backend falls back to other supported Groq models if inaccessible. |
| `GEMINI_API_KEY` | No | unset | Enables Gemini responses when Groq is not configured or fails. |
| `GEMINI_MODEL` | No | built-in Gemini fallback order | Pins a specific Gemini model. |
| `CORS_ORIGINS` | No | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated allowed browser origins for direct API calls. |

### Frontend (`frontend/.env.local`)

| Variable | Required | Default | Purpose |
|---|---:|---|---|
| `BACKEND_API_URL` | No | `http://localhost:8000` | Server-side FastAPI base URL used by Next.js API proxy routes. |

> Use `.env.example` as a template. Never commit real secrets.

## API Reference

| Method | Endpoint | Description |
|---|---|---|
| `GET` | `/health` | Service health + AI configuration/provider status. |
| `GET` | `/` | Basic service info. |
| `POST` | `/api/chat` | Non-streaming chat response (`{"message":"..."}` -> `{"response":"...","mode":"ai|fallback"}`). |
| `POST` | `/api/chat/stream` | Streaming plain-text chat response with `X-AetherChat-Mode` header. |

### Example

```bash
curl -X POST https://aetherchat-api.vercel.app/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message":"What is AetherChat?"}'
```

## Testing & Quality

```bash
# Backend tests
cd backend
python -m pytest -q

# Frontend checks
cd frontend
npm run lint
npm run typecheck
npm run build

# Repository hygiene (from repo root)
python scripts/ci_hygiene.py
```

CI runs on GitHub Actions (`.github/workflows/ci.yml`) with three jobs:
- **Repository hygiene** (secrets/artefacts/encoding/line endings)
- **Backend tests** (pytest)
- **Frontend checks** (lint, typecheck, build)

## Security Notes

- API keys are read from environment variables only; never hardcoded.
- Groq/Gemini credentials are sent only in provider-required headers and never logged.
- Groq failure diagnostics log only safe status/error metadata (no secrets, no auth headers).
- CORS is configurable via environment (`CORS_ORIGINS`).
- `.env` files are ignored; `.env.example` contains placeholders only.
- The app degrades to Smart Mode instead of leaking internals or crashing on provider errors.

## Project Structure

| Path | Responsibility |
| --- | --- |
| `backend/app` | FastAPI routes and provider clients |
| `backend/tests` | Backend regression tests |
| `frontend/app` | Pages and API proxy |
| `frontend/components` | Chat interface |
| `scripts/ci_hygiene.py` | Repository hygiene checks |

## License

MIT · see [LICENSE](LICENSE).
