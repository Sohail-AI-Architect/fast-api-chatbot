"""AetherChat's AI service layer.

Provider precedence:
1. Groq (OpenAI-compatible chat completions) when ``GROQ_API_KEY`` is set.
2. Google Gemini when ``GEMINI_API_KEY`` is set.
3. Smart Mode, a local fallback that keeps replies helpful.

If the preferred live provider fails (quota, network error, bad response), the
next configured provider is tried before falling back to Smart Mode. The chat
endpoints therefore always return a graceful answer instead of a 500 error.
"""

from __future__ import annotations

import logging
import os
import re
import time
from typing import Literal

import requests
from dotenv import load_dotenv

from app.schemas.chat import ChatMode

load_dotenv()

logger = logging.getLogger(__name__)

Provider = Literal["groq", "gemini"]

DEFAULT_GROQ_MODEL = "llama-3.1-8b-instant"
DEFAULT_GROQ_MODELS = (
    "llama-3.1-8b-instant",
    "llama-3.3-70b-versatile",
    "openai/gpt-oss-20b",
)
GROQ_API_URL = "https://api.groq.com/openai/v1/chat/completions"

DEFAULT_MODELS = ("gemini-2.5-flash", "gemini-2.0-flash", "gemini-2.5-flash-lite")
API_BASE_URL = "https://generativelanguage.googleapis.com/v1beta/models"
REQUEST_TIMEOUT_SECONDS = 15
MAX_RETRIES = 2

SYSTEM_INSTRUCTION = (
    "You are AetherChat, a thoughtful, concise AI assistant. "
    "Answer clearly and accurately, use Markdown when it improves readability, "
    "and admit when you are unsure."
)


def get_groq_api_key() -> str | None:
    """Return the configured Groq API key, or ``None`` when it is unset."""
    key = os.getenv("GROQ_API_KEY", "").strip()
    return key or None


def get_gemini_api_key() -> str | None:
    """Return the configured Gemini API key, or ``None`` when it is unset."""
    key = os.getenv("GEMINI_API_KEY", "").strip()
    return key or None


def get_api_key() -> str | None:
    """Backward-compatible alias for the Gemini API key."""
    return get_gemini_api_key()


def get_configured_providers() -> list[Provider]:
    """Return configured live providers in preference order."""
    providers: list[Provider] = []
    if get_groq_api_key():
        providers.append("groq")
    if get_gemini_api_key():
        providers.append("gemini")
    return providers


def get_provider() -> str:
    """Return the primary provider name, or ``"smart"`` when none is configured."""
    providers = get_configured_providers()
    return providers[0] if providers else "smart"


def is_ai_configured() -> bool:
    """Whether any live AI provider is available in the current environment."""
    return bool(get_configured_providers())


def get_groq_models() -> list[str]:
    """Return Groq model candidates, preferring an explicit env override."""
    override = os.getenv("GROQ_MODEL", "").strip()
    if override:
        return [override]
    return list(DEFAULT_GROQ_MODELS)


def get_groq_model() -> str:
    """Return the primary configured Groq model."""
    return get_groq_models()[0]


def get_models() -> list[str]:
    """Return the Gemini model precedence list, allowing an env override."""
    override = os.getenv("GEMINI_MODEL", "").strip()
    return [override] if override else list(DEFAULT_MODELS)


def _has_word(text: str, *words: str) -> bool:
    return any(re.search(rf"\b{re.escape(word)}\b", text) for word in words)


def get_smart_fallback_response(prompt: str) -> str:
    """Return a helpful local reply when no live AI provider is available."""
    prompt_lower = prompt.lower()

    if any(phrase in prompt_lower for phrase in ["who are you", "what are you", "your name", "about yourself"]):
        return (
            "I'm **AetherChat**, an AI assistant built with FastAPI and Next.js. "
            "When a Groq or Gemini API key is configured I use a live model for open-ended answers; "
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
            "I'm running in Smart Mode, so complex calculations need an AI provider key "
            "(Groq or Gemini) to be configured. Ask a straightforward question and I'll do my best to help."
        )

    return (
        f"I'm running in **Smart Mode**, so I can't fully answer *\"{prompt.strip()}\"* right now. "
        "Add a `GROQ_API_KEY` (or `GEMINI_API_KEY`) to unlock full AI responses, or try asking about "
        "programming, AI, or one of the suggested prompts."
    )


def _extract_gemini_text(response: requests.Response) -> str:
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


def _extract_groq_text(response: requests.Response) -> str:
    try:
        data = response.json()
    except ValueError:
        return ""
    if not isinstance(data, dict):
        return ""
    choices = data.get("choices") or []
    for choice in choices:
        if not isinstance(choice, dict):
            continue
        message = choice.get("message") or {}
        if not isinstance(message, dict):
            continue
        content = message.get("content")
        if isinstance(content, str) and content.strip():
            return content.strip()
    return ""


def _safe_groq_error_detail(response: requests.Response) -> str:
    """Extract a non-secret error summary from a Groq error response."""
    try:
        data = response.json()
    except ValueError:
        return "unreadable_error_body"
    if not isinstance(data, dict):
        return "unreadable_error_body"
    error = data.get("error")
    if isinstance(error, dict):
        err_type = error.get("type") or error.get("code") or "unknown_error"
        message = error.get("message") or ""
        # Keep only a short, non-secret summary.
        safe_message = " ".join(str(message).split())[:120]
        return f"{err_type}: {safe_message}" if safe_message else str(err_type)
    return "unknown_error"


def call_groq_api(prompt: str, retries: int = MAX_RETRIES) -> tuple[str, bool]:
    """Call Groq's OpenAI-compatible chat completions endpoint.

    Returns ``(response_text, used_groq)``. The API key is sent in the
    ``Authorization`` header so it never appears in request URLs or logs.
    """
    api_key = get_groq_api_key()
    if not api_key:
        return "", False

    headers = {
        "Content-Type": "application/json",
        "Authorization": f"Bearer {api_key}",
    }
    attempts = max(1, retries)
    for model in get_groq_models():
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": SYSTEM_INSTRUCTION},
                {"role": "user", "content": prompt},
            ],
            "temperature": 0.7,
            "max_tokens": 1024,
        }
        for attempt in range(attempts):
            try:
                response = requests.post(
                    GROQ_API_URL,
                    headers=headers,
                    json=payload,
                    timeout=REQUEST_TIMEOUT_SECONDS,
                )
            except requests.exceptions.Timeout:
                logger.warning("Groq API error: timeout after %ss model=%s (attempt %s/%s)", REQUEST_TIMEOUT_SECONDS, model, attempt + 1, attempts)
                if attempt < attempts - 1:
                    time.sleep(0.4 * (attempt + 1))
                continue
            except requests.exceptions.RequestException as exc:
                logger.warning("Groq API error: network_error %s model=%s (attempt %s/%s)", type(exc).__name__, model, attempt + 1, attempts)
                if attempt < attempts - 1:
                    time.sleep(0.4 * (attempt + 1))
                continue

            if response.status_code == 200:
                text = _extract_groq_text(response)
                if text:
                    return text, True
                logger.warning("Groq API error: HTTP 200 but response contained no usable text model=%s", model)
                break

            logger.warning("Groq API error: HTTP %s - %s (model=%s)", response.status_code, _safe_groq_error_detail(response), model)

            # Wrong/inaccessible model: try next configured model. Auth/rate-limit: stop.
            if response.status_code == 404:
                break
            if response.status_code in {400, 401, 403, 429, 503}:
                return "", False

            if attempt < attempts - 1:
                time.sleep(0.4 * (attempt + 1))

    return "", False


def call_gemini_api(prompt: str, retries: int = MAX_RETRIES) -> tuple[str, bool]:
    """Call the Gemini API, trying models in preference order.

    Returns ``(response_text, used_gemini)``. The API key is sent in the
    ``x-goog-api-key`` header so it never appears in request URLs or logs.
    """
    api_key = get_gemini_api_key()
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
                text = _extract_gemini_text(response)
                if text:
                    return text, True
                break

            if response.status_code in {404, 429, 503}:
                break

            if attempt < attempts - 1:
                time.sleep(0.4 * (attempt + 1))

    return "", False


def _try_provider(provider: Provider, prompt: str) -> str | None:
    """Call one live provider and return its text, or ``None`` on failure."""
    try:
        if provider == "groq":
            text, used_provider = call_groq_api(prompt)
        else:
            text, used_provider = call_gemini_api(prompt)
        return text if used_provider and text else None
    except Exception:  # pragma: no cover - defensive guard for unexpected failures
        logger.exception("Unexpected %s error; trying next provider", provider)
        return None


def generate_reply(prompt: str) -> tuple[str, ChatMode]:
    """Return ``(reply, mode)`` where mode is ``"ai"`` or ``"fallback"``."""
    cleaned = prompt.strip()
    for provider in get_configured_providers():
        response = _try_provider(provider, cleaned)
        if response:
            return response, "ai"
    return get_smart_fallback_response(cleaned), "fallback"


def get_gemini_response(prompt: str) -> str:
    """Backward-compatible helper returning only the reply text."""
    return generate_reply(prompt)[0]
