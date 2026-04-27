from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps.auth import get_optional_current_user
from app.core.database import get_db
from app.core.errors import ServiceError
from app.core.logging import logger
from app.models.auth import User
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.chat_service import ChatService


router = APIRouter(tags=["chat"])


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ChatResponse:
    try:
        return ChatService(db).ask(payload, user=user)
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in chat")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")
