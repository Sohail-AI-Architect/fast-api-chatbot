import os
import re
import time
from collections.abc import Iterator

from fastapi import APIRouter, Response
from fastapi.responses import StreamingResponse
from starlette.concurrency import run_in_threadpool

from app.schemas.chat import ChatMode, ChatRequest, ChatResponse
from app.services.gemini import generate_reply, get_smart_fallback_response

router = APIRouter()

STREAM_DELAY_SECONDS = float(os.getenv("STREAM_DELAY_MS", "14")) / 1000


async def _reply_for(prompt: str) -> tuple[str, ChatMode]:
    """Get a reply, falling back to Smart Mode if anything unexpected happens."""
    try:
        return await run_in_threadpool(generate_reply, prompt)
    except Exception:  # pragma: no cover - defensive guard for unexpected failures
        return get_smart_fallback_response(prompt), "fallback"


def _stream_words(text: str) -> Iterator[str]:
    """Yield reply chunks while preserving newlines and table formatting."""
    # Preserve whitespace (including newlines) so Markdown tables/lists render correctly.
    tokens = re.findall(r"\S+\s*", text)
    for token in tokens:
        yield token
        if STREAM_DELAY_SECONDS > 0:
            time.sleep(STREAM_DELAY_SECONDS)


@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest, response: Response) -> ChatResponse:
    """Return a complete assistant reply with its mode (``ai`` or ``fallback``)."""
    response.headers["Cache-Control"] = "no-store"
    reply, mode = await _reply_for(req.message)
    return ChatResponse(response=reply, mode=mode)


@router.post("/chat/stream")
async def chat_stream(req: ChatRequest) -> StreamingResponse:
    """Stream a reply word by word as plain text, with the mode in a header."""
    reply, mode = await _reply_for(req.message)
    return StreamingResponse(
        _stream_words(reply),
        media_type="text/plain; charset=utf-8",
        headers={
            "X-AetherChat-Mode": mode,
            "Cache-Control": "no-store",
        },
    )
