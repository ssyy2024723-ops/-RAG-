from __future__ import annotations

from fastapi import APIRouter

from app.api.routes.auth import router as auth_router
from app.api.routes.chat import router as chat_router
from app.api.routes.document_types import router as document_types_router
from app.api.routes.documents import router as documents_router
from app.api.routes.kg import router as kg_router
from app.api.routes.sessions import router as sessions_router
from app.api.routes.settings import router as settings_router


api_router = APIRouter()


@api_router.get("")
@api_router.get("/")
def api_root() -> dict[str, str]:
    return {"message": "Enterprise Knowledge Graph Backend API"}


api_router.include_router(chat_router)
api_router.include_router(sessions_router)
api_router.include_router(document_types_router)
api_router.include_router(documents_router)
api_router.include_router(kg_router)
api_router.include_router(settings_router)
api_router.include_router(auth_router)
