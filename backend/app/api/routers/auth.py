from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.current_user import get_current_active_user
from app.db.models.user import User
from app.db.session_maker import get_db_session
from app.schemas.auth import (
    AuthCreateClubOnboardingRequest,
    AuthCreateClubOnboardingResponse,
    AuthLoginRequest,
    AuthRegisterRequest,
    AuthTokenRead,
    AuthUserRead,
)
from app.services.auth import (
    create_club_for_current_user,
    login_user,
    register_user,
    serialize_auth_user,
)


router = APIRouter(
    prefix="/auth",
    tags=["Авторизация"],
)


@router.post(
    "/register",
    response_model=AuthTokenRead,
    status_code=status.HTTP_201_CREATED,
    summary="Зарегистрировать пользователя",
    description="Создаёт новый аккаунт пользователя и сразу возвращает access token.",
)
async def register_endpoint(
    data: AuthRegisterRequest,
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await register_user(db=db, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/login",
    response_model=AuthTokenRead,
    summary="Войти в систему",
    description="Проверяет email и пароль и возвращает access token для авторизации.",
)
async def login_endpoint(
    data: AuthLoginRequest,
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await login_user(db=db, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/me",
    response_model=AuthUserRead,
    summary="Получить текущего пользователя",
    description="Возвращает данные текущего авторизованного пользователя и его роли в клубах.",
)
async def me_endpoint(
    current_user: User = Depends(get_current_active_user),
):
    return serialize_auth_user(current_user)


@router.post(
    "/onboarding/create-club",
    response_model=AuthCreateClubOnboardingResponse,
    status_code=status.HTTP_201_CREATED,
    summary="Создать клуб для текущего пользователя",
    description="Используется в onboarding после регистрации: создаёт клуб и автоматически назначает текущего пользователя владельцем клуба.",
)
async def create_club_onboarding_endpoint(
    data: AuthCreateClubOnboardingRequest,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_club_for_current_user(
            db=db,
            current_user=current_user,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
