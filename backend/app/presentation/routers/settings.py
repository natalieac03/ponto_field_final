from fastapi import APIRouter, Depends
from sqlmodel import Session

from app.application import activity, settings as uc
from app.infrastructure.database import get_session
from app.application.dtos import SettingsRead, SettingsUpdate
from app.presentation.deps import activity_repo, require_admin, settings_repo

router = APIRouter(prefix="/settings", tags=["settings"])


@router.get("", response_model=SettingsRead)
def get_settings(settings=Depends(settings_repo)):
    """Público — o app lê std/h1/h2 (nada sensível)."""
    return uc.get(settings)


@router.get("/work-rules")
def get_work_rules(session: Session = Depends(get_session)):
    """Público (nada sensível): regras de jornada com vigência por data. Antes da
    1ª vigência vale a regra legada (h1/h2 de GET /settings)."""
    from app.application import work_rules
    return [
        {"effective_from": r.effective_from, "weekday_minutes": r.weekday_minutes,
         "saturday_shift_minutes": r.saturday_shift_minutes,
         "alert_minutes": r.alert_minutes, "label": r.label}
        for r in work_rules.list_rules(session)
    ]


@router.put("", response_model=SettingsRead)
def update_settings(data: SettingsUpdate, settings=Depends(settings_repo),
                    logs=Depends(activity_repo), admin: dict = Depends(require_admin)):
    result = uc.update(settings, data)
    activity.log(logs, admin, action="config_alterada",
                 description="Alterou os parâmetros de jornada/configuração", entity_type="settings")
    return result
