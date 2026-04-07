from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.dependencies.current_user import get_current_active_user, require_staff_roles
from app.db.models.user import User
from app.api.dependencies.current_user import require_staff_roles
from app.db.models.staff_membership import StaffRole
from app.db.models.athlete_document import AthleteDocumentType
from app.db.session_maker import get_db_session
from app.schemas.academy import (
    AthleteCreate,
    AthleteGroupAssignmentCreate,
    AthleteGroupAssignmentRead,
    AthleteRead,
    DirectionCreate,
    DirectionRead,
    GroupCreate,
    GroupRead,
    AthleteParentLinkCreate,
    AthleteParentLinkRead,
    ParentCreate,
    ParentRead,
    AthleteDocumentCreate,
    AthleteDocumentRead,
)
from app.services.academy import (
    create_athlete,
    create_athlete_group_assignment,
    create_direction,
    create_group,
    get_athlete_by_id,
    get_direction_by_id,
    get_group_by_id,
    list_athlete_group_assignments,
    list_athletes,
    list_directions,
    list_groups,
    create_parent,
    create_athlete_parent_link,
    get_parent_by_id,
    list_parents,
    list_athlete_parent_links,
    create_athlete_document,
    get_athlete_document_by_id,
    list_athlete_documents,
)


router = APIRouter(
    prefix="/management",
    tags=["Академия"],
)


@router.post(
    "/directions",
    response_model=DirectionRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать направление",
    description="Создаёт новое спортивное направление в выбранном филиале.",
)
async def create_direction_endpoint(
    data: DirectionCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_direction(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/directions",
    response_model=list[DirectionRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список направлений",
    description="Возвращает список направлений. Можно фильтровать по branch_id.",
)
async def list_directions_endpoint(
    branch_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_directions(db=db, branch_id=branch_id, current_user=current_user, active_only=active_only)


@router.get(
    "/directions/{direction_id}",
    response_model=DirectionRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить направление по ID",
    description="Возвращает подробную информацию о направлении.",
)
async def get_direction_endpoint(
    direction_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_direction_by_id(db=db, current_user=current_user, direction_id=direction_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/groups",
    response_model=GroupRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать группу",
    description="Создаёт новую тренировочную группу внутри направления.",
)
async def create_group_endpoint(
    data: GroupCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_group(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/groups",
    response_model=list[GroupRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список групп",
    description="Возвращает список групп. Можно фильтровать по direction_id.",
)
async def list_groups_endpoint(
    direction_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_groups(db=db, direction_id=direction_id, current_user=current_user, active_only=active_only)


@router.get(
    "/groups/{group_id}",
    response_model=GroupRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить группу по ID",
    description="Возвращает подробную информацию о группе.",
)
async def get_group_endpoint(
    group_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_group_by_id(db=db, current_user=current_user, group_id=group_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/athletes",
    response_model=AthleteRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать спортсмена",
    description="Создаёт карточку спортсмена в выбранном клубе.",
)
async def create_athlete_endpoint(
    data: AthleteCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_athlete(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/athletes",
    response_model=list[AthleteRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список спортсменов",
    description="Возвращает список спортсменов. Можно фильтровать по club_id.",
)
async def list_athletes_endpoint(
    club_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_athletes(db=db, club_id=club_id, current_user=current_user, active_only=active_only)


@router.get(
    "/athletes/{athlete_id}",
    response_model=AthleteRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить спортсмена по ID",
    description="Возвращает подробную информацию о спортсмене.",
)
async def get_athlete_endpoint(
    athlete_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_athlete_by_id(db=db, current_user=current_user, athlete_id=athlete_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.post(
    "/athlete-group-assignments",
    response_model=AthleteGroupAssignmentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Добавить спортсмена в группу",
    description="Создаёт активную привязку спортсмена к группе.",
)
async def create_athlete_group_assignment_endpoint(
    data: AthleteGroupAssignmentCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_athlete_group_assignment(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/athlete-group-assignments",
    response_model=list[AthleteGroupAssignmentRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить привязки спортсменов к группам",
    description="Возвращает список привязок спортсменов к группам. Можно фильтровать по athlete_id и group_id.",
)
async def list_athlete_group_assignments_endpoint(
    athlete_id: int | None = None,
    group_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_athlete_group_assignments(
        db=db,
        athlete_id=athlete_id,
        group_id=group_id,
        current_user=current_user,
        active_only=active_only,
    )


@router.post(
    "/parents",
    response_model=ParentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Создать родителя",
    description="Создаёт карточку родителя в выбранном клубе.",
)
async def create_parent_endpoint(
    data: ParentCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_parent(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@router.get(
    "/parents",
    response_model=list[ParentRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список родителей",
    description="Возвращает список родителей. Можно фильтровать по club_id.",
)
async def list_parents_endpoint(
    club_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_parents(
        db=db,
        current_user=current_user,
        club_id=club_id,
        active_only=active_only,
    )


@router.get(
    "/parents/{parent_id}",
    response_model=ParentRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить родителя по ID",
    description="Возвращает подробную информацию о родителе.",
)
async def get_parent_endpoint(
    parent_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_parent_by_id(db=db, current_user=current_user, parent_id=parent_id)
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc



@router.post(
    "/athlete-parent-links",
    response_model=AthleteParentLinkRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Связать родителя со спортсменом",
    description="Создаёт связь между родителем и спортсменом.",
)
async def create_athlete_parent_link_endpoint(
    data: AthleteParentLinkCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_athlete_parent_link(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@router.get(
    "/athlete-parent-links",
    response_model=list[AthleteParentLinkRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить связи родителей и спортсменов",
    description="Возвращает список связей родителей и спортсменов. Можно фильтровать по athlete_id и parent_id.",
)
async def list_athlete_parent_links_endpoint(
    athlete_id: int | None = None,
    parent_id: int | None = None,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_athlete_parent_links(
        db=db,
        current_user=current_user,
        athlete_id=athlete_id,
        parent_id=parent_id,
    )


@router.post(
    "/athlete-documents",
    response_model=AthleteDocumentRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN))],
    summary="Добавить документ спортсмена",
    description="Создаёт новый документ спортсмена и сохраняет его метаданные.",
)
async def create_athlete_document_endpoint(
    data: AthleteDocumentCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_athlete_document(db=db, current_user=current_user, data=data)
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc



@router.get(
    "/athlete-documents",
    response_model=list[AthleteDocumentRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список документов спортсменов",
    description="Возвращает список документов спортсменов. Поддерживает фильтрацию по athlete_id, типу документа и сроку действия.",
)
async def list_athlete_documents_endpoint(
    athlete_id: int | None = None,
    document_type: AthleteDocumentType | None = None,
    current_only: bool = False,
    expired_only: bool = False,
    expiring_in_days: int | None = None,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_athlete_documents(
        db=db,
        current_user=current_user,
        athlete_id=athlete_id,
        document_type=document_type,
        current_only=current_only,
        expired_only=expired_only,
        expiring_in_days=expiring_in_days,
    )



@router.get(
    "/athlete-documents/{document_id}",
    response_model=AthleteDocumentRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить документ спортсмена по ID",
    description="Возвращает подробную информацию о документе спортсмена.",
)
async def get_athlete_document_endpoint(
    document_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_athlete_document_by_id(
            db=db,
            current_user=current_user,
            document_id=document_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
