from typing import Literal

from pydantic import BaseModel, Field, field_validator

ChatMode = Literal["ai", "fallback"]


class ChatRequest(BaseModel):
    message: str = Field(
        ...,
        min_length=1,
        max_length=4000,
        description="The user's chat message.",
        examples=["What is Python?"],
    )

    @field_validator("message")
    @classmethod
    def message_must_not_be_blank(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Message must not be empty")
        return cleaned


class ChatResponse(BaseModel):
    response: str
    mode: ChatMode = "fallback"
