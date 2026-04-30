from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.api.deps.auth import get_optional_current_user
from app.core.database import get_db
from app.core.errors import ServiceError
from app.core.logging import logger
from app.models.auth import User
from app.models.chat import ChatMessage, ChatSession
from app.schemas.chat import ChatRequest, ChatResponse
from app.services.agent_service import AgentService


router = APIRouter(tags=["chat"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.post("/chat", response_model=ChatResponse)
def chat(
    payload: ChatRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ChatResponse:
    try:
        response = AgentService(db).ask(payload, user=user)
        
        if payload.session_id:
            session = db.execute(select(ChatSession).where(ChatSession.id == payload.session_id)).scalar_one_or_none()
            
            if session:
                user_message = ChatMessage(
                    id=str(uuid.uuid4()),
                    session_id=payload.session_id,
                    role="user",
                    content=payload.question,
                    created_at=utc_now(),
                )
                db.add(user_message)
                
                assistant_message = ChatMessage(
                    id=str(uuid.uuid4()),
                    session_id=payload.session_id,
                    role="assistant",
                    content=response.answer,
                    metadata_json=json.dumps({
                        "sources": [s.model_dump() for s in response.sources] if response.sources else [],
                        "graph": response.graph.model_dump() if response.graph else None,
                    }),
                    created_at=utc_now(),
                )
                db.add(assistant_message)
                
                session.updated_at = utc_now()
                db.commit()
        
        return response
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in chat")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")
