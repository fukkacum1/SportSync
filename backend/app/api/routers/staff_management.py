from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.current_user import require_staff_roles
from app.db.models.staff_membership import StaffRole
from app.db.models.user import User
from app.db.session_maker import get_db_session
from app.schemas.staff_management import (
    StaffMembershipRead,
    StaffMembershipRoleUpdate,
)
from app.services.staff_management import (
    activate_staff_membership,
    deactivate_staff_membership,
    get_staff_membership_by_id,
    list_staff_memberships,
    update_staff_membership_role,
)


router = APIRouter(
    prefix="/management",
    tags=["Сотрудники клуба"],
)


@router.get(
    "/staff-memberships",
    response_model=list[StaffMembershipRead],
    summary="Получить список сотрудников клуба",
    description="Возвращает список сотрудников клубов, которыми может управлять текущий пользователь.",
)
async def list_staff_memberships_endpoint(
    club_id: int | None = None,
    role: StaffRole | None = Query(default=None),
    active_only: bool = True,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await list_staff_memberships(
            db=db,
            current_user=current_user,
            club_id=club_id,
            role=role,
            active_only=active_only,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/staff-memberships/{membership_id}",
    response_model=StaffMembershipRead,
    summary="Получить сотрудника клуба по ID",
    description="Возвращает подробную информацию о конкретном сотруднике клуба.",
)
async def get_staff_membership_endpoint(
    membership_id: int,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await get_staff_membership_by_id(
            db=db,
            current_user=current_user,
            membership_id=membership_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch(
    "/staff-memberships/{membership_id}/role",
    response_model=StaffMembershipRead,
    summary="Изменить роль сотрудника",
    description="Меняет роль сотрудника клуба. Доступно только руководителю клуба.",
)
async def update_staff_membership_role_endpoint(
    membership_id: int,
    data: StaffMembershipRoleUpdate,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await update_staff_membership_role(
            db=db,
            current_user=current_user,
            membership_id=membership_id,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/staff-memberships/{membership_id}/deactivate",
    response_model=StaffMembershipRead,
    summary="Деактивировать сотрудника",
    description="Отключает доступ сотрудника к клубу. Доступно только руководителю клуба.",
)
async def deactivate_staff_membership_endpoint(
    membership_id: int,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await deactivate_staff_membership(
            db=db,
            current_user=current_user,
            membership_id=membership_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.post(
    "/staff-memberships/{membership_id}/activate",
    response_model=StaffMembershipRead,
    summary="Активировать сотрудника",
    description="Повторно включает доступ сотрудника к клубу. Доступно только руководителю клуба.",
)
async def activate_staff_membership_endpoint(
    membership_id: int,
    current_user: User = Depends(require_staff_roles(StaffRole.OWNER)),
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await activate_staff_membership(
            db=db,
            current_user=current_user,
            membership_id=membership_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc
