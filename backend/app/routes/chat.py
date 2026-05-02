from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.gemini import get_gemini_response
import time
import json

router = APIRouter()

def stream_response(prompt: str):
    """Generator function that yields response chunks for streaming"""
    try:
        # Get full response from Gemini
        full_response = get_gemini_response(prompt)

        # Stream word by word
        words = full_response.split()
        for i, word in enumerate(words):
            # Add space after word (except last word)
            chunk = word + (" " if i < len(words) - 1 else "")
            yield chunk
            time.sleep(0.03)  # Small delay for smooth streaming effect

    except Exception as e:
        # If anything fails, stream error message
        error_msg = "I apologize, but I encountered an error. Please try again."
        for word in error_msg.split():
            yield word + " "
            time.sleep(0.03)

@router.post("/chat/stream")
async def chat_stream(req: ChatRequest):
    """Streaming endpoint for real-time responses"""
    return StreamingResponse(
        stream_response(req.message),
        media_type="text/plain"
    )

@router.post("/chat", response_model=ChatResponse)
async def chat(req: ChatRequest):
    """Non-streaming endpoint (kept for backward compatibility)"""
    reply = get_gemini_response(req.message)
    return {"response": reply}
