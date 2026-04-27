from __future__ import annotations

import json
import uuid
from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy import select
from sqlalchemy.orm import Session, selectinload

from app.api.deps.auth import get_optional_current_user
from app.core.database import get_db
from app.models.auth import User
from app.models.chat import ChatMessage, ChatSession
from app.schemas.session import (
    ChatMessageSchema,
    ChatSessionSchema,
    ChatSessionWithMessages,
    CreateSessionRequest,
    CreateSessionResponse,
)


router = APIRouter(tags=["sessions"])


def utc_now() -> datetime:
    return datetime.now(timezone.utc)


@router.post("/chat/sessions", response_model=CreateSessionResponse)
def create_session(
    payload: CreateSessionRequest,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> CreateSessionResponse:
    session = ChatSession(
        id=str(uuid.uuid4()),
        title=payload.title,
        user_id=user.id if user else None,
        created_at=utc_now(),
        updated_at=utc_now(),
    )
    db.add(session)
    db.commit()
    db.refresh(session)
    
    return CreateSessionResponse(session=ChatSessionSchema.model_validate(session))


@router.get("/chat/sessions", response_model=list[ChatSessionSchema])
def list_sessions(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
    limit: int = 50,
) -> list[ChatSessionSchema]:
    query = select(ChatSession).order_by(ChatSession.updated_at.desc()).limit(limit)
    
    if user:
        query = query.where((ChatSession.user_id == user.id) | (ChatSession.user_id.is_(None)))
    else:
        query = query.where(ChatSession.user_id.is_(None))
    
    sessions = db.execute(query).scalars().all()
    return [ChatSessionSchema.model_validate(s) for s in sessions]


@router.get("/chat/sessions/{session_id}", response_model=ChatSessionWithMessages)
def get_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ChatSessionWithMessages:
    query = select(ChatSession).where(ChatSession.id == session_id).options(selectinload(ChatSession.messages))
    session = db.execute(query).scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.user_id and (not user or session.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    return ChatSessionWithMessages.model_validate(session)


@router.delete("/chat/sessions/{session_id}")
def delete_session(
    session_id: str,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict[str, str]:
    session = db.execute(select(ChatSession).where(ChatSession.id == session_id)).scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.user_id and (not user or session.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    db.delete(session)
    db.commit()
    
    return {"message": "Session deleted"}


@router.post("/chat/sessions/{session_id}/messages", response_model=ChatMessageSchema)
def add_message(
    session_id: str,
    role: str,
    content: str,
    metadata: dict | None = None,
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> ChatMessageSchema:
    session = db.execute(select(ChatSession).where(ChatSession.id == session_id)).scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.user_id and (not user or session.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    message = ChatMessage(
        id=str(uuid.uuid4()),
        session_id=session_id,
        role=role,
        content=content,
        metadata_json=json.dumps(metadata) if metadata else None,
        created_at=utc_now(),
    )
    db.add(message)
    
    session.updated_at = utc_now()
    db.commit()
    db.refresh(message)
    
    return ChatMessageSchema.model_validate(message)


@router.get("/chat/sessions/{session_id}/export")
def export_session(
    session_id: str,
    format: str = "json",
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> dict:
    query = select(ChatSession).where(ChatSession.id == session_id).options(selectinload(ChatSession.messages))
    session = db.execute(query).scalar_one_or_none()
    
    if not session:
        raise HTTPException(status_code=404, detail="Session not found")
    
    if session.user_id and (not user or session.user_id != user.id):
        raise HTTPException(status_code=403, detail="Access denied")
    
    if format == "json":
        return {
            "session": {
                "id": session.id,
                "title": session.title,
                "created_at": session.created_at.isoformat(),
                "messages": [
                    {
                        "role": msg.role,
                        "content": msg.content,
                        "created_at": msg.created_at.isoformat(),
                    }
                    for msg in sorted(session.messages, key=lambda m: m.created_at)
                ],
            }
        }
    elif format == "markdown":
        lines = [f"# {session.title}", "", f"Created: {session.created_at.isoformat()}", ""]
        for msg in sorted(session.messages, key=lambda m: m.created_at):
            lines.append(f"## {msg.role.capitalize()}")
            lines.append(msg.content)
            lines.append("")
        return {"content": "\n".join(lines), "format": "markdown"}
    else:
        raise HTTPException(status_code=400, detail="Unsupported format")
