from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.current_user import get_current_active_user, require_staff_roles
from app.db.models.staff_invitation import StaffInvitationStatus
from app.db.models.staff_membership import StaffRole
from app.db.models.user import User
from app.db.session_maker import get_db_session
from app.schemas.staff_invitation import (
    StaffInvitationAcceptResponse,
    StaffInvitationCreate,
    StaffInvitationPublicRead,
    StaffInvitationRead,
)
from app.services.staff_invitation import (
    accept_staff_invitation,
    create_staff_invitation,
    get_staff_invitation_by_id,
    get_staff_invitation_by_token_public,
    list_staff_invitations,
    revoke_staff_invitation,
)


router = APIRouter(
    prefix="/staff-invitations",
    tags=["Приглашения сотрудников"],
)


@router.post(
    "",
    response_model=StaffInvitationRead,
    status_code=status.HTTP_201_CREATED,
    summary="Создать приглашение сотруднику",
    description="Создаёт приглашение сотруднику в клуб с заранее выбранной ролью.",
)
async def create_staff_invitation_endpoint(
    data: StaffInvitationCreate,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_staff_invitation(
            db=db,
            current_user=current_user,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "",
    response_model=list[StaffInvitationRead],
    summary="Получить список приглашений сотрудников",
    description="Возвращает приглашения сотрудников по клубам, которыми может управлять текущий пользователь.",
)
async def list_staff_invitations_endpoint(
    club_id: int | None = None,
    status_filter: StaffInvitationStatus | None = Query(default=None, alias="status"),
    active_only: bool = True,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_staff_invitations(
            db=db,
            current_user=current_user,
            club_id=club_id,
            status=status_filter,
            active_only=active_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/{invitation_id}",
    response_model=StaffInvitationRead,
    summary="Получить приглашение по ID",
    description="Возвращает детальную информацию о приглашении сотрудника.",
)
async def get_staff_invitation_endpoint(
    invitation_id: int,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await get_staff_invitation_by_id(
            db=db,
            current_user=current_user,
            invitation_id=invitation_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/{invitation_id}/revoke",
    response_model=StaffInvitationRead,
    summary="Отозвать приглашение",
    description="Переводит активное приглашение в статус revoked.",
)
async def revoke_staff_invitation_endpoint(
    invitation_id: int,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await revoke_staff_invitation(
            db=db,
            current_user=current_user,
            invitation_id=invitation_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/by-token/{token}",
    response_model=StaffInvitationPublicRead,
    summary="Посмотреть приглашение по токену",
    description="Публичный endpoint для проверки приглашения до его принятия.",
)
async def get_staff_invitation_by_token_endpoint(
    token: str,
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await get_staff_invitation_by_token_public(db=db, token=token)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/by-token/{token}/accept",
    response_model=StaffInvitationAcceptResponse,
    summary="Принять приглашение",
    description="Принимает приглашение текущим авторизованным пользователем и создаёт membership в клубе.",
)
async def accept_staff_invitation_endpoint(
    token: str,
    current_user: User = Depends(get_current_active_user),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await accept_staff_invitation(
            db=db,
            current_user=current_user,
            token=token,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
