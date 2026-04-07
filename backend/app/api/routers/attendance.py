from datetime import date

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.ext.asyncio import AsyncSession


from app.db.models.user import User
from app.api.dependencies.current_user import require_staff_roles, get_current_active_user
from app.db.models.staff_membership import StaffRole
from app.db.models.training_session import TrainingSessionStatus
from app.db.session_maker import get_db_session
from app.schemas.attendance import (
    AttendanceRecordCreate,
    AttendanceRecordRead,
    AttendanceRecordUpdate,
    TrainingSessionRead,
    TrainingSessionStatusUpdate,
)

from app.services.attendance import (
    create_attendance_record,
    get_attendance_record_by_id,
    get_training_session_by_id,
    list_attendance_records,
    list_training_sessions,
    update_attendance_record,
    update_training_session_status,
)


router = APIRouter(
    prefix="/management",
    tags=["Посещаемость"],
)


@router.get(
    "/training-sessions",
    response_model=list[TrainingSessionRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список занятий",
    description="Возвращает список занятий. Можно фильтровать по группе, статусу и диапазону дат.",
)
async def list_training_sessions_endpoint(
    group_id: int | None = None,
    status_filter: TrainingSessionStatus | None = None,
    session_date_from: date | None = None,
    session_date_to: date | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_training_sessions(
        db=db,
        current_user=current_user,
        group_id=group_id,
        status=status_filter,
        session_date_from=session_date_from,
        session_date_to=session_date_to,
        active_only=active_only,
    )


@router.get(
    "/training-sessions/{session_id}",
    response_model=TrainingSessionRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить занятие по ID",
    description="Возвращает подробную информацию о конкретном занятии.",
)
async def get_training_session_endpoint(
    session_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_training_session_by_id(
            db=db,
            current_user=current_user,
            session_id=session_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.patch(
    "/training-sessions/{session_id}/status",
    response_model=TrainingSessionRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Изменить статус занятия",
    description="Позволяет завершить, отменить или вернуть занятие в работу.",
)
async def update_training_session_status_endpoint(
    session_id: int,
    data: TrainingSessionStatusUpdate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await update_training_session_status(
            db=db,
            current_user=current_user,
            session_id=session_id,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/training-sessions/{session_id}/attendance",
    response_model=list[AttendanceRecordRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить посещаемость занятия",
    description="Возвращает список отметок посещаемости по выбранному занятию.",
)
async def list_training_session_attendance_endpoint(
    session_id: int,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_attendance_records(
        db=db,
        current_user=current_user,
        training_session_id=session_id,
        active_only=active_only,
    )


@router.post(
    "/attendance-records",
    response_model=AttendanceRecordRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Создать отметку посещаемости",
    description="Создаёт новую отметку посещаемости для спортсмена по занятию.",
)
async def create_attendance_record_endpoint(
    data: AttendanceRecordCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await create_attendance_record(
            db=db,
            current_user=current_user,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.patch(
    "/attendance-records/{record_id}",
    response_model=AttendanceRecordRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Обновить отметку посещаемости",
    description="Изменяет статус посещаемости и комментарий существующей записи.",
)
async def update_attendance_record_endpoint(
    record_id: int,
    data: AttendanceRecordUpdate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await update_attendance_record(
            db=db,
            current_user=current_user,
            record_id=record_id,
            data=data,
        )
    except ValueError as exc:
        raise HTTPException(status_code=400, detail=str(exc)) from exc


@router.get(
    "/attendance-records",
    response_model=list[AttendanceRecordRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список отметок посещаемости",
    description="Возвращает список отметок посещаемости. Можно фильтровать по занятию, спортсмену и группе.",
)
async def list_attendance_records_endpoint(
    training_session_id: int | None = None,
    athlete_id: int | None = None,
    group_id: int | None = None,
    active_only: bool = True,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_attendance_records(
        db=db,
        current_user=current_user,
        training_session_id=training_session_id,
        athlete_id=athlete_id,
        group_id=group_id,
        active_only=active_only,
    )


@router.get(
    "/attendance-records/{record_id}",
    response_model=AttendanceRecordRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить отметку посещаемости по ID",
    description="Возвращает подробную информацию о записи посещаемости.",
)
async def get_attendance_record_endpoint(
    record_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_attendance_record_by_id(
            db=db,
            current_user=current_user,
            record_id=record_id,
        )
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc
