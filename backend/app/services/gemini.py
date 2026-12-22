"""AetherChat's AI service layer.

Calls the Google Gemini REST API when ``GEMINI_API_KEY`` is configured, and
falls back to helpful local replies (Smart Mode) when the key is missing or the
upstream service is unavailable. The chat endpoints therefore always return a
graceful answer instead of failing with a 500 error.
"""

from __future__ import annotations

import logging
import os
import re
import time

import requests
from dotenv import load_dotenv

from app.schemas.chat import ChatMode

load_dotenv()

logger = logging.getLogger(__name__)

DEFAULT_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite")
API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 2

SYSTEM_INSTRUCTION = (
    "You are AetherChat, a thoughtful, concise AI assistant. "
    "Answer clearly and accurately, use Markdown when it improves readability, "
    "and admit when you are unsure."
)


def get_api_key() -> str | None:
    """Return the configured Gemini API key, or ``None`` when it is unset."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return key or None


def is_ai_configured() -> bool:
    """Whether live Gemini responses are available in the current environment."""
    return get_api_key() is not None


def get_models() -> list[str]:
    """Return the model precedence list, allowing an optional environment override."""
    override = os.getenv("GEMINI_MODEL", "").strip()
    return [override] if override else list(DEFAULT_MODELS)


def _has_word(text: str, *words: str) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def get_smart_fallback_response(prompt: str) -> str:
    """Return a helpful local reply when the Gemini API is not available."""
    prompt_lower = prompt.lower()

    if any(phrase in prompt_lower for phrase in ["who are you", "what are you", "your name", "about yourself"]):
        return (
            "I'm **AetherChat**, an AI assistant built with FastAPI and Next.js. "
            "When a Gemini API key is configured I use Google Gemini for open-ended answers; "
            "without one I switch to Smart Mode and answer common questions locally."
        )

    if any(phrase in prompt_lower for phrase in ["thank you", "thanks", "appreciate it"]):
        return "You're welcome! If you have another question or want help drafting something, just ask."

    if any(
        phrase in prompt_lower
        for phrase in ["what can you do", "what can you help", "how can you help", "capabilities", "your features"]
    ):
        return (
            "I can help with writing and editing, brainstorming, study explanations, quick planning, "
            "and everyday questions. Try a specific prompt like *\"Explain quantum computing simply\"* "
            "or *\"Draft a professional email to reschedule a meeting\"*."
        )

    if _has_word(prompt_lower, "hello", "hi", "hey", "greetings") or any(
        phrase in prompt_lower for phrase in ["good morning", "good afternoon", "good evening"]
    ):
        return (
            "Hello! I'm **AetherChat**, your AI assistant. I can help you explore ideas, draft text, "
            "plan projects, and explain complex topics. What would you like to work on?"
        )

    if "python" in prompt_lower:
        return (
            "Python is a high-level, interpreted programming language known for its readability and "
            "versatility. It is widely used for web development, data science, machine learning, "
            "automation, and scripting, and its clear indentation-based syntax makes it a great first language."
        )

    if "javascript" in prompt_lower or _has_word(prompt_lower, "js"):
        return (
            "JavaScript is a versatile programming language primarily used for web development. "
            "It runs in browsers and on servers through Node.js, powering interactive pages and "
            "full-stack applications."
        )

    if _has_word(prompt_lower, "ai", "ml") or any(
        phrase in prompt_lower for phrase in ["artificial intelligence", "machine learning"]
    ):
        return (
            "Artificial Intelligence (AI) is the simulation of human intelligence by machines. "
            "Machine Learning (ML) is a subset of AI in which systems learn patterns from data "
            "to improve their performance without being explicitly programmed for every case."
        )

    if any(char in prompt for char in ["+", "-", "*", "/", "="]) or _has_word(
        prompt_lower, "calculate", "math", "sum"
    ):
        return (
            "I'm running in Smart Mode, so complex calculations need the Gemini API to be configured. "
            "Ask a straightforward question and I'll do my best to help."
        )

    return (
        f"I'm running in **Smart Mode**, so I can't fully answer *\"{prompt.strip()}\"* right now. "
        "Add a `GEMINI_API_KEY` to unlock full Gemini responses, or try asking about programming, "
        "AI, or one of the suggested prompts."
    )


def _extract_text(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    candidates = data.get("candidates") or []
    for candidate in candidates:
        if not isinstance(candidate, dict):
            continue
        content = candidate.get("content") or {}
        if not isinstance(content, dict):
            continue
        for part in content.get("parts") or []:
            if not isinstance(part, dict):
                continue
            text = part.get("text")
            if isinstance(text, str) and text.strip():
                return text.strip()
    return ""


def call_gemini_api(prompt: str, retries: int = MAX_RETRIES) -> tuple[str, bool]:
    """Call the Gemini API, trying models in preference order.

    Returns ``(response_text, used_gemini)``. The API key is sent in the
    ``x-goog-api-key`` header so it never appears in request URLs or logs.
    """
    api_key = get_api_key()
    if not api_key:
        return "", False

    headers = {
        "Content-Type": "application/json",
        "x-goog-api-key": api_key,
    }
    payload = {
        "systemInstruction": {"parts": [{"text": SYSTEM_INSTRUCTION}]},
        "contents": [{"role": "user", "parts": [{"text": prompt}]}],
        "generationConfig": {"temperature": 0.7, "maxOutputTokens": 1024},
    }

    attempts = max(1, retries)
    for model in get_models():
        url = f"{API_BASE_URL}/{model}:generateContent"
        for attempt in range(attempts):
            try:
                response = requests.post(
                    url,
                    headers=headers,
                    json=payload,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except requests.exceptions.RequestException:
                if attempt < attempts - 1:
                    time.sleep(0.4 * (attempt + 1))
                continue

            if response.status_code == 200:
                text = _extract_text(response)
                if text:
                    return text, True
                break

            if response.status_code in {404, 429, 503}:
                break

            if attempt < attempts - 1:
                time.sleep(0.4 * (attempt + 1))

    return "", False


def generate_reply(prompt: str) -> tuple[str, ChatMode]:
    """Return ``(reply, mode)`` where mode is ``"ai"`` or ``"fallback"``."""
    cleaned = prompt.strip()
    try:
        response, is_from_gemini = call_gemini_api(cleaned)
        if is_from_gemini and response:
            return response, "ai"
    except Exception:  # pragma: no cover - defensive guard for unexpected failures
        logger.exception("Unexpected Gemini error; using Smart Mode fallback")
    return get_smart_fallback_response(cleaned), "fallback"


def get_gemini_response(prompt: str) -> str:
    """Backward-compatible helper returning only the reply text."""
    return generate_reply(prompt)[0]
