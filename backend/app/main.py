import os

from dotenv import load_dotenv
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routes.chat import router as chat_router
from app.services.gemini import get_provider, is_ai_configured

load_dotenv()

SERVICE_NAME = "AetherChat"
DEFAULT_CORS_ORIGINS = "http://localhost:3000,http://127.0.0.1:3000"


def get_cors_origins() -> list[str]:
    raw = os.getenv("CORS_ORIGINS", DEFAULT_CORS_ORIGINS)
    origins = [origin.strip() for origin in raw.split(",") if origin.strip()]
    if origins:
        return origins
    return [origin.strip() for origin in DEFAULT_CORS_ORIGINS.split(",")]


app = FastAPI(
    title="AetherChat API",
    description=(
        "Backend for AetherChat, a polished AI chatbot. Uses Groq when GROQ_API_KEY "
        "is configured, then Google Gemini when GEMINI_API_KEY is configured, and "
        "falls back to helpful Smart Mode replies otherwise."
    ),
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=get_cors_origins(),
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(chat_router, prefix="/api")


@app.get("/")
async def root() -> dict[str, str]:
    return {"name": "AetherChat API", "status": "running", "docs": "/docs"}


@app.get("/health")
async def health() -> dict[str, object]:
    return {
        "status": "ok",
        "service": SERVICE_NAME,
        "ai_configured": is_ai_configured(),
        "provider": get_provider(),
    }
