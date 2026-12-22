# AetherChat

[![CI](https://github.com/Sohail-AI-Architect/fast-api-chatbot/actions/workflows/ci.yml/badge.svg)](https://github.com/Sohail-AI-Architect/fast-api-chatbot/actions/workflows/ci.yml)
[![License: MIT](https://img.shields.io/badge/License-MIT-4f46d6.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?logo=python&logoColor=white)](backend/requirements.txt)
[![Next.js](https://img.shields.io/badge/Next.js-16-000000?logo=nextdotjs&logoColor=white)](frontend/package.json)

**AetherChat** is a polished, production-minded AI chat application: a **FastAPI** backend that streams answers from **Google Gemini** when a key is configured, paired with a calm, modern **Next.js + Tailwind CSS** interface that never crashes when the AI service is offline or unconfigured.

> **Always answers, gracefully.** With a `GEMINI_API_KEY`, AetherChat uses Google Gemini. Without one — or if the upstream API is slow, rate-limited, or unreachable — it switches to **Smart Mode**, a local fallback that keeps the conversation useful instead of returning a 500 error.

---

## Features

- **Elegant chat UI** — refined warm-ivory palette, editorial serif wordmark, responsive desktop and mobile layout, soft shadows, hover states, and reduced-motion support.
- **Real streaming replies** — words arrive progressively with a typing indicator while AetherChat thinks.
- **Clear conversation state** — timestamps, quick-prompt chips, suggestion cards, message log with accessible live region, and one-click **New chat** reset.
- **Graceful fallback everywhere** — missing API key, exhausted quota, network failure, or an offline backend all produce a friendly message instead of a broken screen.
- **Streaming and non-streaming APIs** — `POST /api/chat/stream` for real-time UI and `POST /api/chat` for simple JSON clients.
- **Strict input validation** — Pydantic trims and bounds messages (1–4000 characters), rejecting blank or oversized payloads with `422`.
- **Security-minded defaults** — API keys travel in the `x-goog-api-key` header (never in URLs), CORS origins are configurable, secrets stay in environment variables, and error handlers never leak stack traces.
- **Tested and automated** — pytest suite with mocked Gemini responses plus CI jobs for hygiene, backend tests, frontend lint, type check, and production build.

---

## Architecture

```text
Browser (Next.js App Router + React 19)
   │  POST /api/chat/stream   (same-origin, streamed plain text)
   ▼
Next.js route handlers  ──►  FastAPI backend (http://localhost:8000)
   │                              │
   │                              ├─ Gemini configured?  ──►  Google Gemini API
   │                              └─ otherwise / failure  ──►  Smart Mode fallback
   ▼
Rendered Markdown reply with mode header (ai | fallback | offline)
```

- **Frontend** (`frontend/`): Next.js 16 App Router, React 19, TypeScript strict mode, Tailwind CSS v4, `react-markdown`, `lucide-react`.
- **Backend** (`backend/`): FastAPI, Pydantic v2, `requests`, `python-dotenv`, Uvicorn.
- **Proxy routes** (`frontend/app/api/chat/`): keep the backend URL server-side via `BACKEND_API_URL` (default `http://localhost:8000`) and translate failures into friendly fallback messages.

---

## Tech Stack

| Layer | Technology |
| --- | --- |
| Frontend | Next.js 16.2, React 19.2, TypeScript 5, Tailwind CSS 4, lucide-react, react-markdown |
| Backend | Python 3.11+, FastAPI, Pydantic 2, Uvicorn, requests, python-dotenv |
| AI provider | Google Gemini REST API (`gemini-2.5-flash`, `gemini-2.0-flash`, `gemini-2.5-flash-lite`) with Smart Mode fallback |
| Testing | pytest, FastAPI TestClient (`httpx`) |
| CI | GitHub Actions — hygiene, backend tests, frontend lint, type check, build |

---

## Quick Start

**Prerequisites:** Python 3.11+ and Node.js 20.9+ (Node 22 recommended).

### 1. Backend

```bash
cd backend
python -m venv .venv
# Windows: .venv\Scripts\activate
# macOS / Linux:
source .venv/bin/activate
pip install -r requirements-dev.txt
cp .env.example .env   # optional: add GEMINI_API_KEY; leave empty for Smart Mode
uvicorn app.main:app --reload --port 8000
```

The API is now at `http://localhost:8000` (interactive docs at `/docs`, health check at `/health`).

### 2. Frontend

```bash
cd frontend
npm ci
npm run dev
```

Open **http://localhost:3000** and start chatting. No API key is required to try the app: without one, replies come from Smart Mode.

### Environment variables

Backend (`backend/.env`, see `backend/.env.example`):

| Variable | Required | Default | Purpose |
| --- | --- | --- | --- |
| `GEMINI_API_KEY` | No | unset | Enables live Google Gemini replies. Leave unset for Smart Mode. |
| `GEMINI_MODEL` | No | tries 3 models | Pins one Gemini model instead of the built-in fallback order. |
| `CORS_ORIGINS` | No | `http://localhost:3000,http://127.0.0.1:3000` | Comma-separated browser origins allowed to call the backend directly. |
| `STREAM_DELAY_MS` | No | `14` | Per-word delay in the streaming endpoint (set `0` for instant responses). |

Frontend (optional, server-side only):

| Variable | Default | Purpose |
| --- | --- | --- |
| `BACKEND_API_URL` | `http://localhost:8000` | Base URL the Next.js route handlers use to reach FastAPI. |

> Never commit real `.env` values. `.env.example` contains placeholders only, and `.gitignore` excludes local environment files.

---

## API Reference

| Method | Path | Description |
| --- | --- | --- |
| `GET` | `/` | Service status (`name`, `status`, `docs`). |
| `GET` | `/health` | Health probe: `{"status": "ok", "service": "AetherChat", "ai_configured": bool}`. |
| `POST` | `/api/chat` | JSON reply: `{"response": "...", "mode": "ai" \| "fallback"}`. |
| `POST` | `/api/chat/stream` | Streams the reply word by word as `text/plain`, with `X-AetherChat-Mode` header. |
| `POST` | `frontend /api/chat` | Same-origin JSON proxy for the FastAPI chat endpoint. |
| `POST` | `frontend /api/chat/stream` | Same-origin streaming proxy used by the UI. |

Example request:

```bash
curl -X POST http://localhost:8000/api/chat \
  -H "Content-Type: application/json" \
  -d '{"message": "What is Python?"}'
```

Validation rules: `message` must be a non-blank string of at most 4000 characters; otherwise the API returns `422` with details.

---

## Testing

```bash
# Backend (runs fully offline with a mocked Gemini client)
cd backend
pip install -r requirements-dev.txt
python -m pytest

# Frontend
cd frontend
npm run lint
npm run typecheck
npm run build
```

The backend suite covers the root and health endpoints, Smart Mode fallback replies, input validation, successful mocked Gemini calls, quota exhaustion and network failures, streaming headers, and CORS for the local frontend.

Repository hygiene (run from the root):

```bash
python scripts/ci_hygiene.py
```

The hygiene check fails on secrets, local `.env` files, dependency or build directories, BOM or CRLF line endings, and nested Git repositories.

---

## Project Structure

```text
fast-api-chatbot/
├── .github/workflows/ci.yml      # Hygiene + backend tests + frontend checks
├── backend/
│   ├── app/
│   │   ├── main.py               # FastAPI app, CORS, /health, /
│   │   ├── routes/chat.py        # /api/chat and /api/chat/stream
│   │   ├── schemas/chat.py       # Pydantic request/response models
│   │   └── services/gemini.py    # Gemini client + Smart Mode fallback
│   ├── tests/                    # pytest API suite (mocked Gemini)
│   ├── .env.example
│   ├── pytest.ini
│   └── requirements*.txt
├── frontend/
│   ├── app/
│   │   ├── api/chat/             # Streaming + JSON proxy route handlers
│   │   ├── globals.css           # Design tokens, typography, motion
│   │   ├── icon.svg              # AetherChat app icon
│   │   ├── layout.tsx            # Fonts and metadata
│   │   └── page.tsx              # Ambient background + ChatBox
│   ├── components/ChatBox.tsx    # Chat UI
│   └── types/chat.ts
├── scripts/ci_hygiene.py
├── LICENSE
└── README.md
```

---

## Security Notes

- Secrets are read only from environment variables; `.env` files are git-ignored.
- Gemini API keys are sent in the `x-goog-api-key` header, never in query strings or logs.
- Backend exception handlers return friendly messages and never expose internals.
- Frontend proxy routes validate payloads, apply request timeouts, and degrade to a readable offline reply.
- `next.config.ts` disables the `X-Powered-By` header.

---

## License

Released under the [MIT License](LICENSE). © 2026 Sohail-AI-Architect.
