from fastapi import APIRouter

from app.api.deps import SettingsDep

router = APIRouter()


@router.get("")
def health_check(settings: SettingsDep) -> dict[str, str]:
    return {"message": settings.welcome_message}
