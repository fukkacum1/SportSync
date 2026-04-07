from fastapi import APIRouter

from app.core.config import settings


router = APIRouter()


@router.get(
    path="/health",
    summary="Проверка состояния приложения",
)
async def healthcheck() -> dict:
    return {
        "status": "ok",
        "service": settings.APP_TITLE,
        "debug": settings.DEBUG,
    }
