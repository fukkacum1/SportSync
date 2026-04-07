from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.ext.asyncio import AsyncSession

from app.db.session_maker import get_db_session
from app.schemas.extra_training import (
    ExtraTrainingBookingCancel,
    ExtraTrainingBookingCreate,
    ExtraTrainingBookingRead,
    ExtraTrainingBookingStatusUpdate,
    ExtraTrainingSlotCreate,
    ExtraTrainingSlotRead,
    ExtraTrainingSlotStatusUpdate,
)

from app.api.dependencies.current_user import require_staff_roles, get_current_active_user
from app.db.models.user import User
from app.db.models.staff_membership import StaffRole
from app.db.models.extra_training_booking import ExtraTrainingBookingStatus
from app.db.models.extra_training_slot import ExtraTrainingFormat, ExtraTrainingSlotStatus
from app.services.extra_training import (
    book_extra_training_slot,
    cancel_extra_training_booking,
    create_extra_training_slot,
    get_extra_training_booking_by_id,
    get_extra_training_slot_by_id,
    list_extra_training_bookings,
    list_extra_training_slots,
    update_extra_training_booking_status,
    update_extra_training_slot_status,
)


router = APIRouter(
    prefix="/extra-training",
    tags=["Дополнительные тренировки"],
)


@router.post(
    "/slots",
    response_model=ExtraTrainingSlotRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Создать слот дополнительной тренировки",
)
async def create_extra_training_slot_endpoint(
    data: ExtraTrainingSlotCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        slot = await create_extra_training_slot(db=db, current_user=current_user, data=data)
        return await get_extra_training_slot_by_id(db=db, current_user=current_user, slot_id=slot.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/slots",
    response_model=list[ExtraTrainingSlotRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список слотов дополнительных тренировок",
)
async def list_extra_training_slots_endpoint(
    coach_staff_membership_id: int | None = None,
    hall_id: int | None = None,
    status_filter: ExtraTrainingSlotStatus | None = Query(default=None, alias="status"),
    format_filter: ExtraTrainingFormat | None = Query(default=None, alias="format"),
    branch_id: int | None = None,
    future_only: bool = False,
    start_from: datetime | None = None,
    start_to: datetime | None = None,
    only_available: bool = False,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_extra_training_slots(
        db=db,
        current_user=current_user,
        coach_staff_membership_id=coach_staff_membership_id,
        hall_id=hall_id,
        branch_id=branch_id,
        future_only=future_only,
        status=status_filter,
        format=format_filter,
        start_from=start_from,
        start_to=start_to,
        only_available=only_available,
    )


@router.get(
    "/slots/{slot_id}",
    response_model=ExtraTrainingSlotRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить слот дополнительной тренировки по ID",
)
async def get_extra_training_slot_endpoint(
    slot_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_extra_training_slot_by_id(db=db, current_user=current_user, slot_id=slot_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.get(
    "/slots/{slot_id}/bookings",
    response_model=list[ExtraTrainingBookingRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить записи конкретного слота дополнительной тренировки",
)
async def list_extra_training_slot_bookings_endpoint(
    slot_id: int,
    active_only: bool = False,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_extra_training_bookings(
        db=db,
        current_user=current_user,
        extra_training_slot_id=slot_id,
        active_only=active_only,
    )


@router.post(
    "/bookings",
    response_model=ExtraTrainingBookingRead,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Записать спортсмена на дополнительную тренировку",
)
async def book_extra_training_slot_endpoint(
    data: ExtraTrainingBookingCreate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        booking = await book_extra_training_slot(db=db, current_user=current_user, data=data)
        return await get_extra_training_booking_by_id(db=db, current_user=current_user, booking_id=booking.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc


@router.get(
    "/bookings",
    response_model=list[ExtraTrainingBookingRead],
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить список записей на дополнительные тренировки",
)
async def list_extra_training_bookings_endpoint(
    extra_training_slot_id: int | None = None,
    athlete_id: int | None = None,
    status_filter: ExtraTrainingBookingStatus | None = Query(default=None, alias="status"),
    active_only: bool = False,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    return await list_extra_training_bookings(
        db=db,
        current_user=current_user,
        extra_training_slot_id=extra_training_slot_id,
        athlete_id=athlete_id,
        status=status_filter,
        active_only=active_only,
    )


@router.get(
    "/bookings/{booking_id}",
    response_model=ExtraTrainingBookingRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Получить запись на дополнительную тренировку по ID",
)
async def get_extra_training_booking_endpoint(
    booking_id: int,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        return await get_extra_training_booking_by_id(db=db, current_user=current_user, booking_id=booking_id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail=str(exc),
        ) from exc


@router.patch(
    "/bookings/{booking_id}/cancel",
    response_model=ExtraTrainingBookingRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Отменить запись на дополнительную тренировку",
)
async def cancel_extra_training_booking_endpoint(
    booking_id: int,
    data: ExtraTrainingBookingCancel,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        booking = await cancel_extra_training_booking(
            db=db,
            current_user=current_user,
            booking_id=booking_id,
            data=data,
        )
        return await get_extra_training_booking_by_id(db=db, current_user=current_user, booking_id=booking.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

@router.patch(
    "/bookings/{booking_id}/status",
    response_model=ExtraTrainingBookingRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Изменить статус записи на дополнительную тренировку",
)
async def update_extra_training_booking_status_endpoint(
    booking_id: int,
    data: ExtraTrainingBookingStatusUpdate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        booking = await update_extra_training_booking_status(
            db=db,
            current_user=current_user,
            booking_id=booking_id,
            data=data,
        )
        return await get_extra_training_booking_by_id(db=db, current_user=current_user, booking_id=booking.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc

@router.patch(
    "/slots/{slot_id}/status",
    response_model=ExtraTrainingSlotRead,
    dependencies=[Depends(require_staff_roles(StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH))],
    summary="Изменить статус слота дополнительной тренировки",
)
async def update_extra_training_slot_status_endpoint(
    slot_id: int,
    data: ExtraTrainingSlotStatusUpdate,
    db: AsyncSession = Depends(get_db_session),
    current_user: User = Depends(get_current_active_user),
):
    try:
        slot = await update_extra_training_slot_status(
            db=db,
            current_user=current_user,
            slot_id=slot_id,
            data=data,
        )
        return await get_extra_training_slot_by_id(db=db, current_user=current_user, slot_id=slot.id)
    except ValueError as exc:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=str(exc),
        ) from exc
