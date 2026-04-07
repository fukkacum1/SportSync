from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.current_user import require_staff_roles, get_current_active_user
from app.db.models.staff_membership import StaffRole
from app.db.models.user import User

from app.db.session_maker import get_db_session
from app.schemas.organization import (
    BranchCreate,
    BranchRead,
    ClubCreate,
    ClubRead,
    HallCreate,
    HallRead,
)
from app.services.organization import (
    create_branch,
    create_club,
    create_hall,
    get_branch_by_id,
    get_club_by_id,
    get_hall_by_id,
    list_branches,
    list_clubs,
    list_halls,
)


router = APIRouter(
    prefix="/management",
    tags=["Организация"],
)


@router.post(
    "/clubs",
    response_model=ClubRead,
    status_code=status.HTTP_201_CREATED,
    include_in_schema=False,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER))],
    summary="Создать клуб",
    description="Служебный endpoint создания клуба. Для onboarding лучше использовать /auth/onboarding/create-club.",
)
async def create_club_endpoint(
    data: ClubCreate,
    db: AsyncSession = Depends(get_db_session),
):
    try:
        return await create_club(db=db, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/clubs",
    response_model=list[ClubRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список клубов",
    description="Возвращает список клубов, доступных текущему сотруднику.",
)
async def list_clubs_endpoint(
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_clubs(db=db, current_user=current_user, active_only=active_only)


@router.get(
    "/clubs/{club_id}",
    response_model=ClubRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить клуб по ID",
    description="Возвращает подробную информацию о клубе.",
)
async def get_club_endpoint(
    club_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_club_by_id(db=db, current_user=current_user, club_id=club_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/branches",
    response_model=BranchRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать филиал",
    description="Создаёт новый филиал внутри клуба.",
)
async def create_branch_endpoint(
    data: BranchCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_branch(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/branches",
    response_model=list[BranchRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список филиалов",
    description="Возвращает список филиалов. Можно фильтровать по club_id.",
)
async def list_branches_endpoint(
    club_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User =Depends(get_current_active_user),
):
    return await list_branches(db=db, club_id=club_id, current_user=current_user, active_only=active_only)


@router.get(
    "/branches/{branch_id}",
    response_model=BranchRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить филиал по ID",
    description="Возвращает подробную информацию о филиале.",
)
async def get_branch_endpoint(
    branch_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_branch_by_id(db=db, current_user=current_user, branch_id=branch_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/halls",
    response_model=HallRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать зал",
    description="Создаёт новый тренировочный зал внутри филиала.",
)
async def create_hall_endpoint(
    data: HallCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_hall(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/halls",
    response_model=list[HallRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список залов",
    description="Возвращает список залов. Можно фильтровать по branch_id.",
)
async def list_halls_endpoint(
    branch_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_halls(
        db=db,
        current_user=current_user,
        branch_id=branch_id,
        active_only=active_only,
    )


@router.get(
    "/halls/{hall_id}",
    response_model=HallRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить зал по ID",
    description="Возвращает подробную информацию о зале.",
)
async def get_hall_endpoint(
    hall_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_hall_by_id(db=db, current_user=current_user, hall_id=hall_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
