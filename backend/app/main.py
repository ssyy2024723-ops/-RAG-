from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from app.api.routes.fake_model_api import router as fake_model_api_router
from app.api.router import api_router
from app.core.config import get_settings
from app.core.errors import ServiceError, error_detail
from app.core.database import SessionLocal, ensure_schema_ready, verify_database_connection
from app.services.auth_service import AuthService
from app.services.settings_service import SettingsService
from app.workers.processing import get_processing_worker


def create_app() -> FastAPI:
    settings = get_settings()

    @asynccontextmanager
    async def lifespan(_: FastAPI):
        settings.storage_root_path.mkdir(parents=True, exist_ok=True)
        settings.raw_upload_path.mkdir(parents=True, exist_ok=True)
        settings.parsed_upload_path.mkdir(parents=True, exist_ok=True)
        settings.temp_upload_path.mkdir(parents=True, exist_ok=True)
        verify_database_connection()
        ensure_schema_ready()
        with SessionLocal() as db:
            AuthService(db).ensure_default_users()
            SettingsService(db).ensure_defaults()
        worker = get_processing_worker()
        worker.start()
        worker.resume_pending_jobs()
        yield
        worker.stop()
        try:
            from app.services.lightrag_service import _LIGHTRAG_ASYNC_LOOP_RUNNER
            _LIGHTRAG_ASYNC_LOOP_RUNNER.stop()
        except Exception:
            pass

    app = FastAPI(title=settings.app_name, lifespan=lifespan)

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origins or ["*"],
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.exception_handler(ServiceError)
    async def handle_service_error(_: Request, exc: ServiceError) -> JSONResponse:
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": error_detail(exc.code, exc.message)},
        )

    @app.get("/")
    def root() -> dict[str, str]:
        return {"message": settings.app_name}

    app.include_router(fake_model_api_router)
    app.include_router(api_router, prefix=settings.api_prefix)
    return app


app = create_app()
