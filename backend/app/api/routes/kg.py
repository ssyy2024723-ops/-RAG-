from __future__ import annotations

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.core.database import get_db
from app.core.errors import ServiceError
from app.core.logging import logger
from app.schemas.graph import GraphResponse, GraphSearchResponse
from app.services.kg_service import KgService


router = APIRouter(prefix="/kg", tags=["knowledge-graph"])


@router.get("/search", response_model=GraphSearchResponse)
def search_graph(
    q: str = "",
    document_id: str | None = None,
    limit: int = Query(default=20, ge=1, le=40),
    db: Session = Depends(get_db),
) -> GraphSearchResponse:
    try:
        return KgService(db).search(q, document_id=document_id, limit=limit)
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in search_graph")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")


@router.get("/graph", response_model=GraphResponse)
def get_graph(
    document_id: str | None = None,
    focus_entity_id: str | None = None,
    hops: int = Query(default=1, ge=1, le=2),
    limit: int = Query(default=12, ge=4, le=40),
    db: Session = Depends(get_db),
) -> GraphResponse:
    try:
        return KgService(db).graph(
            document_id=document_id,
            focus_entity_id=focus_entity_id,
            hops=hops,
            limit=limit,
        )
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in get_graph")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")
