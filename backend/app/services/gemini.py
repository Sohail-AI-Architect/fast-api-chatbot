import os
import requests
import time
from dotenv import load_dotenv

load_dotenv()

api_key = os.getenv("GEMINI_API_KEY")
if not api_key:
    raise ValueError("GEMINI_API_KEY not found in environment variables")


def get_smart_fallback_response(prompt: str) -> str:
    """Intelligent fallback responses based on message content"""
    prompt_lower = prompt.lower()

    # Greetings
    if any(word in prompt_lower for word in ["hello", "hi", "hey", "greetings"]):
        return "Hello! I'm an AI assistant powered by Google Gemini. How can I help you today?"

    # Identity questions
    if any(phrase in prompt_lower for phrase in ["who are you", "what are you", "your name"]):
        return "I'm an AI chatbot assistant built with FastAPI and Next.js, powered by Google Gemini. I'm here to help answer your questions and have conversations with you!"

    # Python questions
    if "python" in prompt_lower:
        return "Python is a high-level, interpreted programming language known for its simplicity and readability. It's widely used for web development, data science, machine learning, automation, and more. Python emphasizes code readability with its use of significant indentation."

    # JavaScript questions
    if "javascript" in prompt_lower or "js" in prompt_lower:
        return "JavaScript is a versatile programming language primarily used for web development. It runs in browsers and on servers (Node.js), enabling interactive web pages and full-stack applications."

    # AI/ML questions
    if any(word in prompt_lower for word in ["ai", "artificial intelligence", "machine learning", "ml"]):
        return "Artificial Intelligence (AI) is the simulation of human intelligence by machines. Machine Learning (ML) is a subset of AI that enables systems to learn and improve from experience without being explicitly programmed."

    # Math questions
    if any(char in prompt for char in ["+", "-", "*", "/", "="]) or any(word in prompt_lower for word in ["calculate", "math", "sum"]):
        return "I can help with math! For complex calculations, I'd need the Gemini API to be available. However, for simple arithmetic, feel free to ask and I'll do my best to help."

    # Help/capabilities
    if any(word in prompt_lower for word in ["help", "can you", "what can you do", "capabilities"]):
        return "I can help you with various tasks including answering questions, explaining concepts, having conversations, and providing information on many topics. I work best when the Gemini API is available, but I can still assist with common queries!"

    # Default response
    return f"I understand you're asking about: '{prompt}'. I'm currently running in fallback mode due to API limitations, but I'm here to help! Could you rephrase your question or ask about common topics like programming, technology, or general knowledge?"


def call_gemini_api(prompt: str, retries: int = 3) -> tuple[str, bool]:
    """
    Call Gemini API with retry logic
    Returns: (response_text, is_from_gemini)
    """
    # Try different models in order of preference
    models = [
        "gemini-1.5-flash",
        "gemini-2.0-flash-lite",
        "gemini-2.5-flash-lite"
    ]

    for model in models:
        url = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent?key={api_key}"

        headers = {
            "Content-Type": "application/json"
        }

        # Enhanced prompt for better responses
        enhanced_prompt = f"You are a helpful AI assistant. Answer the following question clearly and concisely:\n\n{prompt}"

        data = {
            "contents": [{
                "parts": [{
                    "text": enhanced_prompt
                }]
            }]
        }

        for attempt in range(retries):
            try:
                response = requests.post(url, headers=headers, json=data, timeout=15)

                if response.status_code == 200:
                    result = response.json()
                    text = result["candidates"][0]["content"]["parts"][0]["text"]
                    return text, True

                # If quota exhausted or unavailable, try next model
                if response.status_code in [429, 503, 404]:
                    break

                # For other errors, retry
                if attempt < retries - 1:
                    time.sleep(1 * (attempt + 1))  # Exponential backoff

            except requests.exceptions.Timeout:
                if attempt < retries - 1:
                    time.sleep(1)
                continue
            except Exception as e:
                if attempt < retries - 1:
                    time.sleep(1)
                continue

    # All attempts failed
    return "", False


def get_gemini_response(prompt: str) -> str:
    """
    Main function to get response - tries Gemini API first, falls back to smart responses
    """
    # Try Gemini API
    response, is_from_gemini = call_gemini_api(prompt)

    if is_from_gemini and response:
        return response

    # Fallback to smart responses
    return get_smart_fallback_response(prompt)
