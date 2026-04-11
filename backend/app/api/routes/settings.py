from __future__ import annotations

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.api.deps.auth import get_optional_current_user, require_admin
from app.core.database import get_db
from app.models.auth import User
from app.schemas.settings import SettingsResponse, SettingsUpdateRequest
from app.services.settings_service import SettingsService


router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("/models", response_model=SettingsResponse)
def get_settings(
    db: Session = Depends(get_db),
    user: User | None = Depends(get_optional_current_user),
) -> SettingsResponse:
    return SettingsService(db).get_for_user(user)


@router.put("/models", response_model=SettingsResponse)
def update_settings(
    payload: SettingsUpdateRequest,
    db: Session = Depends(get_db),
    _: User = Depends(require_admin),
) -> SettingsResponse:
    return SettingsService(db).update(payload)
