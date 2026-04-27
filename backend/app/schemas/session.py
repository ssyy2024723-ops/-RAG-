from __future__ import annotations

from datetime import datetime

from pydantic import BaseModel, Field


class ChatMessageSchema(BaseModel):
    id: str
    session_id: str
    role: str
    content: str
    metadata_json: str | None = None
    created_at: datetime

    class Config:
        from_attributes = True


class ChatSessionSchema(BaseModel):
    id: str
    title: str
    user_id: str | None = None
    created_at: datetime
    updated_at: datetime

    class Config:
        from_attributes = True


class ChatSessionWithMessages(ChatSessionSchema):
    messages: list[ChatMessageSchema] = Field(default_factory=list)


class CreateSessionRequest(BaseModel):
    title: str = Field(default="New Chat")


class CreateSessionResponse(BaseModel):
    session: ChatSessionSchema
