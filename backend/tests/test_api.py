from typing import Any

import pytest
from fastapi.testclient import TestClient

from app.routes import chat as chat_routes
from app.services import gemini


class FakeResponse:
    def __init__(self, status_code: int, payload: Any = None) -> None:
        self.status_code = status_code
        self._payload = payload

    def json(self) -> Any:
        if self._payload is None:
            raise ValueError("No JSON body")
        return self._payload


def test_root_reports_service_status(client: TestClient) -> None:
    response = client.get("/")
    assert response.status_code == 200
    body = response.json()
    assert body["name"] == "AetherChat API"
    assert body["status"] == "running"


def test_health_without_api_key(client: TestClient) -> None:
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "service": "AetherChat", "ai_configured": False}


def test_health_with_api_key(monkeypatch: pytest.MonkeyPatch, client: TestClient) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json()["ai_configured"] is True


def test_chat_falls_back_gracefully_without_key(client: TestClient) -> None:
    response = client.post("/api/chat", json={"message": "Hello!"})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "fallback"
    assert "AetherChat" in body["response"]


def test_chat_python_fallback_answer(client: TestClient) -> None:
    response = client.post("/api/chat", json={"message": "What is Python?"})
    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "fallback"
    assert "Python is a high-level" in body["response"]


@pytest.mark.parametrize(
    "payload",
    [
        {},
        {"message": ""},
        {"message": "   "},
        {"message": "x" * 4001},
    ],
)
def test_chat_rejects_invalid_messages(client: TestClient, payload: dict[str, str]) -> None:
    response = client.post("/api/chat", json=payload)
    assert response.status_code == 422


def test_chat_uses_gemini_when_configured(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    captured: dict[str, Any] = {}

    def fake_post(url: str, headers: dict[str, str], json: dict[str, Any], timeout: int) -> FakeResponse:
        captured["url"] = url
        captured["headers"] = headers
        captured["json"] = json
        captured["timeout"] = timeout
        return FakeResponse(
            200,
            {"candidates": [{"content": {"parts": [{"text": "Gemini answer about Python."}]}}]},
        )

    monkeypatch.setattr(gemini.requests, "post", fake_post)

    response = client.post("/api/chat", json={"message": "What is Python?"})

    assert response.status_code == 200
    assert response.json() == {"response": "Gemini answer about Python.", "mode": "ai"}
    assert captured["headers"]["x-goog-api-key"] == "test-key-not-real"
    assert "key=" not in captured["url"]
    assert captured["url"].endswith(":generateContent")
    assert captured["json"]["contents"][0]["parts"][0]["text"] == "What is Python?"
    assert captured["timeout"] == gemini.REQUEST_TIMEOUT_SECONDS


def test_chat_falls_back_when_gemini_quota_is_exhausted(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    calls: list[str] = []

    def fake_post(url: str, **_: Any) -> FakeResponse:
        calls.append(url)
        return FakeResponse(429, {})

    monkeypatch.setattr(gemini.requests, "post", fake_post)

    response = client.post("/api/chat", json={"message": "Hello"})

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "fallback"
    assert body["response"]
    assert len(calls) == len(gemini.DEFAULT_MODELS)


def test_chat_falls_back_on_network_error(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(gemini.time, "sleep", lambda _seconds: None)

    def fake_post(*args: Any, **kwargs: Any) -> FakeResponse:
        raise gemini.requests.exceptions.ConnectionError("offline")

    monkeypatch.setattr(gemini.requests, "post", fake_post)

    response = client.post("/api/chat", json={"message": "Tell me about AI"})

    assert response.status_code == 200
    body = response.json()
    assert body["mode"] == "fallback"
    assert "Artificial Intelligence" in body["response"]


def test_stream_fallback_without_key(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setattr(chat_routes, "STREAM_DELAY_SECONDS", 0.0)

    response = client.post("/api/chat/stream", json={"message": "What is Python?"})

    assert response.status_code == 200
    assert response.headers["content-type"].startswith("text/plain")
    assert response.headers["x-aetherchat-mode"] == "fallback"
    assert "Python is a high-level" in response.text


def test_stream_reports_ai_mode_when_gemini_responds(
    monkeypatch: pytest.MonkeyPatch, client: TestClient
) -> None:
    monkeypatch.setattr(chat_routes, "STREAM_DELAY_SECONDS", 0.0)
    monkeypatch.setenv("GEMINI_API_KEY", "test-key-not-real")
    monkeypatch.setattr(
        gemini.requests,
        "post",
        lambda *args, **kwargs: FakeResponse(
            200,
            {"candidates": [{"content": {"parts": [{"text": "Streamed answer."}]}}]},
        ),
    )

    response = client.post("/api/chat/stream", json={"message": "Hi"})

    assert response.status_code == 200
    assert response.headers["x-aetherchat-mode"] == "ai"
    assert response.text.strip() == "Streamed answer."


def test_cors_allows_local_frontend(client: TestClient) -> None:
    response = client.options(
        "/api/chat",
        headers={
            "Origin": "http://localhost:3000",
            "Access-Control-Request-Method": "POST",
        },
    )
    assert response.status_code == 200
    assert response.headers.get("access-control-allow-origin") == "http://localhost:3000"
