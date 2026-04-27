from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps.auth import get_optional_current_user, require_admin
from app.core.database import get_db
from app.core.errors import ServiceError
from app.core.logging import logger
from app.models.auth import User
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest
from app.services.settings_service import SettingsService


router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/models", response_model=SettingsResponse)
def get_settings(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SettingsResponse:
    try:
        return SettingsService(db).get_for_user(user)
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in get_settings")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")


@router.put("/models", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> SettingsResponse:
    try:
        return SettingsService(db).update(payload)
    except ServiceError:
        raise
    except Exception as e:
        logger.exception("Unexpected error in update_settings")
        raise ServiceError(status_code=500, code="INTERNAL_ERROR", message="An unexpected error occurred")
