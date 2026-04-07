from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy import func, select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models import branch
from app.db.models.user import User
from app.db.models.athlete import Athlete
from app.db.models.athlete_parent_link import AthleteParentLink
from app.db.models.extra_training_booking import (
    ExtraTrainingBooking,
    ExtraTrainingBookingStatus,
)
from app.db.models.extra_training_slot import (
    ExtraTrainingFormat,
    ExtraTrainingSlot,
    ExtraTrainingSlotStatus,
)
from app.db.models.group_schedule_slot import GroupScheduleSlot, Weekday
from app.db.models.group_schedule_slot_coach import GroupScheduleSlotCoach
from app.db.models.hall import Hall
from app.db.models.parent import Parent
from app.db.models.staff_branch_assignment import StaffBranchAssignment
from app.db.models.staff_membership import StaffMembership
from app.db.models.training_session import TrainingSession, TrainingSessionStatus
from app.schemas.extra_training import (
    ExtraTrainingBookingCancel,
    ExtraTrainingBookingCreate,
    ExtraTrainingBookingRead,
    ExtraTrainingBookingStatusUpdate,
    ExtraTrainingSlotCreate,
    ExtraTrainingSlotRead,
    ExtraTrainingSlotStatusUpdate,
)
from app.services.access import ensure_user_can_read_club, get_readable_club_ids




WEEKDAY_MAP = {
    0: Weekday.MONDAY,
    1: Weekday.TUESDAY,
    2: Weekday.WEDNESDAY,
    3: Weekday.THURSDAY,
    4: Weekday.FRIDAY,
    5: Weekday.SATURDAY,
    6: Weekday.SUNDAY,
}


def _to_local_weekday(value: datetime) -> Weekday:
    return WEEKDAY_MAP[value.weekday()]


def _to_local_time(value: datetime) -> time:
    return value.timetz().replace(tzinfo=None)


def _serialize_slot(slot: ExtraTrainingSlot) -> ExtraTrainingSlotRead:
    booked_places = sum(
        1
        for booking in slot.bookings
        if booking.is_active and booking.status == ExtraTrainingBookingStatus.BOOKED
    )
    available_places = max(slot.capacity - booked_places, 0)

    coach_full_name = None
    if slot.coach_staff_membership is not None and slot.coach_staff_membership.user is not None:
        coach_full_name = slot.coach_staff_membership.user.full_name

    hall_name = None
    branch_id = None
    branch_name = None
    if slot.hall is not None:
        hall_name = slot.hall.name
        if slot.hall.branch is not None:
            branch_id = slot.hall.branch.id
            branch_name = slot.hall.branch.name

    is_bookable = (
        slot.is_active
        and slot.status == ExtraTrainingSlotStatus.OPEN
        and available_places > 0
        and slot.start_at > datetime.now(timezone.utc)
    )

    return ExtraTrainingSlotRead(
        id=slot.id,
        coach_staff_membership_id=slot.coach_staff_membership_id,
        coach_full_name=coach_full_name,
        hall_id=slot.hall_id,
        hall_name=hall_name,
        branch_id=branch_id,
        branch_name=branch_name,
        start_at=slot.start_at,
        end_at=slot.end_at,
        format=slot.format,
        capacity=slot.capacity,
        activity_name=slot.activity_name,
        description=slot.description,
        price_amount=slot.price_amount,
        currency=slot.currency,
        status=slot.status,
        is_active=slot.is_active,
        booked_places=booked_places,
        available_places=available_places,
        is_bookable=is_bookable,
        created_at=slot.created_at,
        updated_at=slot.updated_at,
    )



def _serialize_booking(booking: ExtraTrainingBooking) -> ExtraTrainingBookingRead:
    slot = booking.extra_training_slot

    athlete_full_name = None
    if booking.athlete is not None:
        athlete_full_name = booking.athlete.full_name

    booked_by_parent_full_name = None
    if booking.booked_by_parent is not None:
        booked_by_parent_full_name = booking.booked_by_parent.full_name

    booked_by_staff_full_name = None
    if (
        booking.booked_by_staff_membership is not None
        and booking.booked_by_staff_membership.user is not None
    ):
        booked_by_staff_full_name = booking.booked_by_staff_membership.user.full_name

    return ExtraTrainingBookingRead(
        id=booking.id,
        extra_training_slot_id=booking.extra_training_slot_id,
        athlete_id=booking.athlete_id,
        athlete_full_name=athlete_full_name,
        booked_by_parent_id=booking.booked_by_parent_id,
        booked_by_parent_full_name=booked_by_parent_full_name,
        booked_by_staff_membership_id=booking.booked_by_staff_membership_id,
        booked_by_staff_full_name=booked_by_staff_full_name,
        status=booking.status,
        slot_start_at=slot.start_at if slot is not None else None,
        slot_end_at=slot.end_at if slot is not None else None,
        slot_activity_name=slot.activity_name if slot is not None else None,
        booked_at=booking.booked_at,
        canceled_at=booking.canceled_at,
        cancellation_reason=booking.cancellation_reason,
        notes=booking.notes,
        is_active=booking.is_active,
        created_at=booking.created_at,
        updated_at=booking.updated_at,
    )

def _get_slot_club_id(slot: ExtraTrainingSlot) -> int | None:
    if slot.coach_staff_membership is not None:
        return slot.coach_staff_membership.club_id

    if slot.hall is not None and slot.hall.branch is not None:
        return slot.hall.branch.club_id

    return None


def _get_booking_club_id(booking: ExtraTrainingBooking) -> int | None:
    if booking.extra_training_slot is None:
        return None
    return _get_slot_club_id(booking.extra_training_slot)


async def _get_active_staff_membership_or_raise(
    db: AsyncSession,
    staff_membership_id: int,
) -> StaffMembership:
    result = await db.execute(
        select(StaffMembership).where(
            StaffMembership.id == staff_membership_id,
            StaffMembership.is_active.is_(True),
        )
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise ValueError("Сотрудник клуба не найден или неактивен")
    return membership


async def _get_active_hall_or_raise(
    db: AsyncSession,
    hall_id: int,
) -> Hall:
    result = await db.execute(
        select(Hall)
        .options(selectinload(Hall.branch))
        .where(
            Hall.id == hall_id,
            Hall.is_active.is_(True),
        )
    )
    hall = result.scalar_one_or_none()
    if hall is None:
        raise ValueError("Зал не найден или неактивен")
    return hall


async def _get_active_athlete_or_raise(
    db: AsyncSession,
    athlete_id: int,
) -> Athlete:
    result = await db.execute(
        select(Athlete).where(
            Athlete.id == athlete_id,
            Athlete.is_active.is_(True),
        )
    )
    athlete = result.scalar_one_or_none()
    if athlete is None:
        raise ValueError("Спортсмен не найден или неактивен")
    return athlete


async def _get_active_parent_or_raise(
    db: AsyncSession,
    parent_id: int,
) -> Parent:
    result = await db.execute(
        select(Parent).where(
            Parent.id == parent_id,
            Parent.is_active.is_(True),
        )
    )
    parent = result.scalar_one_or_none()
    if parent is None:
        raise ValueError("Родитель не найден или неактивен")
    return parent


async def _ensure_parent_linked_to_athlete(
    db: AsyncSession,
    parent_id: int,
    athlete_id: int,
) -> None:
    result = await db.execute(
        select(AthleteParentLink).where(
            AthleteParentLink.parent_id == parent_id,
            AthleteParentLink.athlete_id == athlete_id,
        )
    )
    link = result.scalar_one_or_none()
    if link is None:
        raise ValueError("Этот родитель не привязан к выбранному спортсмену")


async def _get_extra_training_slot_or_raise(
    db: AsyncSession,
    slot_id: int,
) -> ExtraTrainingSlot:
    result = await db.execute(
        select(ExtraTrainingSlot)
        .options(
            selectinload(ExtraTrainingSlot.coach_staff_membership).selectinload(StaffMembership.user),
            selectinload(ExtraTrainingSlot.hall).selectinload(Hall.branch),
            selectinload(ExtraTrainingSlot.bookings),
        )
        .where(
            ExtraTrainingSlot.id == slot_id,
            ExtraTrainingSlot.is_active.is_(True),
        )
    )
    slot = result.scalar_one_or_none()
    if slot is None:
        raise ValueError("Слот дополнительной тренировки не найден")
    return slot


async def _get_extra_training_booking_or_raise(
    db: AsyncSession,
    booking_id: int,
) -> ExtraTrainingBooking:
    result = await db.execute(
        select(ExtraTrainingBooking)
        .options(
            selectinload(ExtraTrainingBooking.extra_training_slot)
            .selectinload(ExtraTrainingSlot.coach_staff_membership),
            selectinload(ExtraTrainingBooking.extra_training_slot)
            .selectinload(ExtraTrainingSlot.hall)
            .selectinload(Hall.branch),
            selectinload(ExtraTrainingBooking.athlete),
            selectinload(ExtraTrainingBooking.booked_by_parent),
            selectinload(ExtraTrainingBooking.booked_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(ExtraTrainingBooking.id == booking_id)
    )
    booking = result.scalar_one_or_none()
    if booking is None:
        raise ValueError("Запись на дополнительную тренировку не найдена")
    return booking



async def _ensure_staff_has_branch_access(
    db: AsyncSession,
    staff_membership_id: int,
    branch_id: int,
) -> None:
    result = await db.execute(
        select(StaffBranchAssignment).where(
            StaffBranchAssignment.staff_membership_id == staff_membership_id,
            StaffBranchAssignment.branch_id == branch_id,
            StaffBranchAssignment.is_active.is_(True),
        )
    )
    assignment = result.scalar_one_or_none()
    if assignment is None:
        raise ValueError("Сотрудник не привязан к филиалу выбранного зала")


async def _ensure_no_extra_slot_coach_conflict(
    db: AsyncSession,
    coach_staff_membership_id: int,
    start_at: datetime,
    end_at: datetime,
) -> None:
    result = await db.execute(
        select(ExtraTrainingSlot).where(
            ExtraTrainingSlot.coach_staff_membership_id == coach_staff_membership_id,
            ExtraTrainingSlot.is_active.is_(True),
            ExtraTrainingSlot.status != ExtraTrainingSlotStatus.CANCELED,
            ExtraTrainingSlot.start_at < end_at,
            ExtraTrainingSlot.end_at > start_at,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("У тренера уже есть другая дополнительная тренировка в это время")


async def _ensure_no_extra_slot_hall_conflict(
    db: AsyncSession,
    hall_id: int,
    start_at: datetime,
    end_at: datetime,
) -> None:
    result = await db.execute(
        select(ExtraTrainingSlot).where(
            ExtraTrainingSlot.hall_id == hall_id,
            ExtraTrainingSlot.is_active.is_(True),
            ExtraTrainingSlot.status != ExtraTrainingSlotStatus.CANCELED,
            ExtraTrainingSlot.start_at < end_at,
            ExtraTrainingSlot.end_at > start_at,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Выбранный зал уже занят в это время другой дополнительной тренировкой")


async def _ensure_no_regular_schedule_hall_conflict(
    db: AsyncSession,
    hall_id: int,
    weekday: Weekday,
    start_time: time,
    end_time: time,
) -> None:
    result = await db.execute(
        select(GroupScheduleSlot).where(
            GroupScheduleSlot.hall_id == hall_id,
            GroupScheduleSlot.is_active.is_(True),
            GroupScheduleSlot.weekday == weekday,
            GroupScheduleSlot.start_time < end_time,
            GroupScheduleSlot.end_time > start_time,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Выбранный зал уже занят в это время в основном расписании")


async def _ensure_no_regular_schedule_coach_conflict(
    db: AsyncSession,
    coach_staff_membership_id: int,
    weekday: Weekday,
    start_time: time,
    end_time: time,
) -> None:
    result = await db.execute(
        select(GroupScheduleSlotCoach)
        .join(
            GroupScheduleSlot,
            GroupScheduleSlot.id == GroupScheduleSlotCoach.group_schedule_slot_id,
        )
        .where(
            GroupScheduleSlotCoach.staff_membership_id == coach_staff_membership_id,
            GroupScheduleSlotCoach.is_active.is_(True),
            GroupScheduleSlot.is_active.is_(True),
            GroupScheduleSlot.weekday == weekday,
            GroupScheduleSlot.start_time < end_time,
            GroupScheduleSlot.end_time > start_time,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Тренер уже занят в это время в основном расписании")


async def _ensure_no_training_session_hall_conflict(
    db: AsyncSession,
    hall_id: int,
    session_date: date,
    start_time: time,
    end_time: time,
) -> None:
    result = await db.execute(
        select(TrainingSession).where(
            TrainingSession.hall_id == hall_id,
            TrainingSession.is_active.is_(True),
            TrainingSession.status != TrainingSessionStatus.CANCELED,
            TrainingSession.session_date == session_date,
            TrainingSession.start_time < end_time,
            TrainingSession.end_time > start_time,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Выбранный зал уже занят в это время проведённым или запланированным занятием")


async def _ensure_no_training_session_coach_conflict(
    db: AsyncSession,
    coach_staff_membership_id: int,
    session_date: date,
    start_time: time,
    end_time: time,
) -> None:
    result = await db.execute(
        select(TrainingSession).where(
            TrainingSession.conducted_by_staff_membership_id == coach_staff_membership_id,
            TrainingSession.is_active.is_(True),
            TrainingSession.status != TrainingSessionStatus.CANCELED,
            TrainingSession.session_date == session_date,
            TrainingSession.start_time < end_time,
            TrainingSession.end_time > start_time,
        )
    )
    if result.scalar_one_or_none() is not None:
        raise ValueError("Тренер уже занят в это время другим занятием")


async def _count_active_bookings(
    db: AsyncSession,
    extra_training_slot_id: int,
) -> int:
    result = await db.execute(
        select(func.count(ExtraTrainingBooking.id)).where(
            ExtraTrainingBooking.extra_training_slot_id == extra_training_slot_id,
            ExtraTrainingBooking.is_active.is_(True),
            ExtraTrainingBooking.status == ExtraTrainingBookingStatus.BOOKED,
        )
    )
    return result.scalar_one()


async def create_extra_training_slot(
    db: AsyncSession,
    current_user: User,
    data: ExtraTrainingSlotCreate,
) -> ExtraTrainingSlot:
    if data.end_at <= data.start_at:
        raise ValueError("Время окончания должно быть больше времени начала")

    if data.format == ExtraTrainingFormat.INDIVIDUAL and data.capacity != 1:
        raise ValueError("Для индивидуальной тренировки capacity должно быть равно 1")

    coach_membership = await _get_active_staff_membership_or_raise(
        db=db,
        staff_membership_id=data.coach_staff_membership_id,
    )
    hall = await _get_active_hall_or_raise(
        db=db,
        hall_id=data.hall_id,
    )

    if coach_membership.club_id != hall.branch.club_id:
        raise ValueError("Тренер и зал должны относиться к одному клубу")

    ensure_user_can_read_club(current_user, coach_membership.club_id)

    weekday = _to_local_weekday(data.start_at)
    start_time = _to_local_time(data.start_at)
    end_time = _to_local_time(data.end_at)
    session_date = data.start_at.date()

    await _ensure_staff_has_branch_access(
        db=db,
        staff_membership_id=coach_membership.id,
        branch_id=hall.branch_id,
    )
    await _ensure_no_extra_slot_coach_conflict(
        db=db,
        coach_staff_membership_id=data.coach_staff_membership_id,
        start_at=data.start_at,
        end_at=data.end_at,
    )
    await _ensure_no_extra_slot_hall_conflict(
        db=db,
        hall_id=data.hall_id,
        start_at=data.start_at,
        end_at=data.end_at,
    )
    await _ensure_no_regular_schedule_coach_conflict(
        db=db,
        coach_staff_membership_id=data.coach_staff_membership_id,
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
    )
    await _ensure_no_regular_schedule_hall_conflict(
        db=db,
        hall_id=data.hall_id,
        weekday=weekday,
        start_time=start_time,
        end_time=end_time,
    )
    await _ensure_no_training_session_coach_conflict(
        db=db,
        coach_staff_membership_id=data.coach_staff_membership_id,
        session_date=session_date,
        start_time=start_time,
        end_time=end_time,
    )
    await _ensure_no_training_session_hall_conflict(
        db=db,
        hall_id=data.hall_id,
        session_date=session_date,
        start_time=start_time,
        end_time=end_time,
    )

    slot = ExtraTrainingSlot(
        coach_staff_membership_id=data.coach_staff_membership_id,
        hall_id=data.hall_id,
        start_at=data.start_at,
        end_at=data.end_at,
        format=data.format,
        capacity=data.capacity,
        activity_name=data.activity_name,
        description=data.description,
        price_amount=data.price_amount,
        currency=data.currency,
    )

    db.add(slot)
    await db.commit()
    await db.refresh(slot)
    return slot



async def get_extra_training_slot_by_id(
    db: AsyncSession,
    current_user: User,
    slot_id: int,
) -> ExtraTrainingSlotRead:
    slot = await _get_extra_training_slot_or_raise(db=db, slot_id=slot_id)
    club_id = _get_slot_club_id(slot)
    if club_id is None:
        raise ValueError("Не удалось определить клуб слота дополнительной тренировки")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_slot(slot)


async def list_extra_training_slots(
    db: AsyncSession,
    current_user: User,
    coach_staff_membership_id: int | None = None,
    hall_id: int | None = None,
    branch_id: int | None = None,
    status: ExtraTrainingSlotStatus | None = None,
    format: ExtraTrainingFormat | None = None,
    start_from: datetime | None = None,
    start_to: datetime | None = None,
    only_available: bool = False,
    future_only: bool = False,
) -> list[ExtraTrainingSlotRead]:
    from app.db.models.branch import Branch

    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(ExtraTrainingSlot)
        .join(ExtraTrainingSlot.hall)
        .join(Hall.branch)
        .options(
            selectinload(ExtraTrainingSlot.bookings),
            selectinload(ExtraTrainingSlot.coach_staff_membership).selectinload(StaffMembership.user),
            selectinload(ExtraTrainingSlot.hall).selectinload(Hall.branch),
        )
        .where(
            ExtraTrainingSlot.is_active.is_(True),
            Branch.club_id.in_(readable_club_ids),
        )
        .order_by(ExtraTrainingSlot.start_at)
    )

    if coach_staff_membership_id is not None:
        coach_membership = await _get_active_staff_membership_or_raise(
            db=db,
            staff_membership_id=coach_staff_membership_id,
        )
        ensure_user_can_read_club(current_user, coach_membership.club_id)
        stmt = stmt.where(
            ExtraTrainingSlot.coach_staff_membership_id == coach_staff_membership_id
        )

    if hall_id is not None:
        hall = await _get_active_hall_or_raise(db=db, hall_id=hall_id)
        ensure_user_can_read_club(current_user, hall.branch.club_id)
        stmt = stmt.where(ExtraTrainingSlot.hall_id == hall_id)

    if branch_id is not None:
        branch_result = await db.execute(
            select(Branch).where(Branch.id == branch_id)
        )
        branch = branch_result.scalar_one_or_none()
        if branch is None:
            raise ValueError("Филиал не найден")
        ensure_user_can_read_club(current_user, branch.club_id)
        stmt = stmt.where(Hall.branch_id == branch_id)

    if status is not None:
        stmt = stmt.where(ExtraTrainingSlot.status == status)
    if format is not None:
        stmt = stmt.where(ExtraTrainingSlot.format == format)
    if start_from is not None:
        stmt = stmt.where(ExtraTrainingSlot.start_at >= start_from)
    if start_to is not None:
        stmt = stmt.where(ExtraTrainingSlot.start_at <= start_to)
    if future_only:
        stmt = stmt.where(ExtraTrainingSlot.start_at > datetime.now(timezone.utc))

    result = await db.execute(stmt)
    slots = result.scalars().all()

    items: list[ExtraTrainingSlotRead] = []
    for slot in slots:
        item = _serialize_slot(slot)
        if only_available and item.available_places <= 0:
            continue
        items.append(item)

    return items



async def get_extra_training_booking_by_id(
    db: AsyncSession,
    current_user: User,
    booking_id: int,
) -> ExtraTrainingBookingRead:
    booking = await _get_extra_training_booking_or_raise(db=db, booking_id=booking_id)
    club_id = _get_booking_club_id(booking)
    if club_id is None:
        raise ValueError("Не удалось определить клуб записи на дополнительную тренировку")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_booking(booking)



async def list_extra_training_bookings(
    db: AsyncSession,
    current_user: User,
    extra_training_slot_id: int | None = None,
    athlete_id: int | None = None,
    status: ExtraTrainingBookingStatus | None = None,
    active_only: bool = False,
) -> list[ExtraTrainingBookingRead]:
    from app.db.models.branch import Branch

    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(ExtraTrainingBooking)
        .join(ExtraTrainingBooking.extra_training_slot)
        .join(ExtraTrainingSlot.hall)
        .join(Hall.branch)
        .options(
            selectinload(ExtraTrainingBooking.extra_training_slot)
            .selectinload(ExtraTrainingSlot.coach_staff_membership),
            selectinload(ExtraTrainingBooking.extra_training_slot)
            .selectinload(ExtraTrainingSlot.hall)
            .selectinload(Hall.branch),
            selectinload(ExtraTrainingBooking.athlete),
            selectinload(ExtraTrainingBooking.booked_by_parent),
            selectinload(ExtraTrainingBooking.booked_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(ExtraTrainingBooking.booked_at.desc())
    )

    if extra_training_slot_id is not None:
        slot = await _get_extra_training_slot_or_raise(db=db, slot_id=extra_training_slot_id)
        club_id = _get_slot_club_id(slot)
        if club_id is None:
            raise ValueError("Не удалось определить клуб слота дополнительной тренировки")
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(
            ExtraTrainingBooking.extra_training_slot_id == extra_training_slot_id
        )

    if athlete_id is not None:
        athlete = await _get_active_athlete_or_raise(db=db, athlete_id=athlete_id)
        ensure_user_can_read_club(current_user, athlete.club_id)
        stmt = stmt.where(ExtraTrainingBooking.athlete_id == athlete_id)

    if status is not None:
        stmt = stmt.where(ExtraTrainingBooking.status == status)

    if active_only:
        stmt = stmt.where(ExtraTrainingBooking.is_active.is_(True))

    result = await db.execute(stmt)
    bookings = result.scalars().all()
    return [_serialize_booking(booking) for booking in bookings]



async def book_extra_training_slot(
    db: AsyncSession,
    current_user: User,
    data: ExtraTrainingBookingCreate,
) -> ExtraTrainingBooking:
    slot = await _get_extra_training_slot_or_raise(
        db=db,
        slot_id=data.extra_training_slot_id,
    )
    athlete = await _get_active_athlete_or_raise(
        db=db,
        athlete_id=data.athlete_id,
    )

    club_id = _get_slot_club_id(slot)
    if club_id is None:
        raise ValueError("Не удалось определить клуб слота дополнительной тренировки")

    ensure_user_can_read_club(current_user, club_id)

    now = datetime.now(timezone.utc)

    if slot.status != ExtraTrainingSlotStatus.OPEN:
        raise ValueError("Запись возможна только на открытые слоты")

    if slot.start_at <= now:
        raise ValueError("Нельзя записаться на уже начавшуюся или прошедшую тренировку")

    if athlete.club_id != slot.coach_staff_membership.club_id:
        raise ValueError("Спортсмен не относится к клубу выбранной тренировки")

    if data.booked_by_parent_id is not None:
        parent = await _get_active_parent_or_raise(
            db=db,
            parent_id=data.booked_by_parent_id,
        )
        if parent.club_id != athlete.club_id:
            raise ValueError("Родитель и спортсмен должны относиться к одному клубу")
        await _ensure_parent_linked_to_athlete(
            db=db,
            parent_id=parent.id,
            athlete_id=athlete.id,
        )

    if data.booked_by_staff_membership_id is not None:
        staff_membership = await _get_active_staff_membership_or_raise(
            db=db,
            staff_membership_id=data.booked_by_staff_membership_id,
        )
        if staff_membership.club_id != athlete.club_id:
            raise ValueError("Сотрудник и спортсмен должны относиться к одному клубу")

    existing_result = await db.execute(
        select(ExtraTrainingBooking)
        .options(selectinload(ExtraTrainingBooking.extra_training_slot))
        .where(
            ExtraTrainingBooking.extra_training_slot_id == data.extra_training_slot_id,
            ExtraTrainingBooking.athlete_id == data.athlete_id,
        )
    )
    existing_booking = existing_result.scalar_one_or_none()

    if existing_booking is not None and existing_booking.is_active:
        raise ValueError("Спортсмен уже записан на эту тренировку")

    active_bookings_count = await _count_active_bookings(
        db=db,
        extra_training_slot_id=data.extra_training_slot_id,
    )
    if active_bookings_count >= slot.capacity:
        raise ValueError("Свободных мест на эту тренировку нет")

    if existing_booking is not None:
        existing_booking.booked_by_parent_id = data.booked_by_parent_id
        existing_booking.booked_by_staff_membership_id = data.booked_by_staff_membership_id
        existing_booking.status = ExtraTrainingBookingStatus.BOOKED
        existing_booking.booked_at = now
        existing_booking.canceled_at = None
        existing_booking.cancellation_reason = None
        existing_booking.notes = data.notes
        existing_booking.is_active = True

        await db.commit()
        await db.refresh(existing_booking)
        return existing_booking

    booking = ExtraTrainingBooking(
        extra_training_slot_id=data.extra_training_slot_id,
        athlete_id=data.athlete_id,
        booked_by_parent_id=data.booked_by_parent_id,
        booked_by_staff_membership_id=data.booked_by_staff_membership_id,
        notes=data.notes,
    )

    db.add(booking)
    await db.commit()
    await db.refresh(booking)
    return booking



async def cancel_extra_training_booking(
    db: AsyncSession,
    current_user: User,
    booking_id: int,
    data: ExtraTrainingBookingCancel,
    cancel_deadline_hours: int = 24,
) -> ExtraTrainingBooking:
    booking = await _get_extra_training_booking_or_raise(db=db, booking_id=booking_id)

    club_id = _get_booking_club_id(booking)
    if club_id is None:
        raise ValueError("Не удалось определить клуб записи на дополнительную тренировку")

    ensure_user_can_read_club(current_user, club_id)

    if booking.status == ExtraTrainingBookingStatus.CANCELED:
        raise ValueError("Запись уже отменена")

    if booking.status in (
        ExtraTrainingBookingStatus.ATTENDED,
        ExtraTrainingBookingStatus.NO_SHOW,
    ):
        raise ValueError("Нельзя отменить уже завершённую запись")

    now = datetime.now(timezone.utc)
    cancel_deadline = booking.extra_training_slot.start_at - timedelta(
        hours=cancel_deadline_hours
    )

    if now > cancel_deadline:
        raise ValueError(
            f"Отменить запись можно не позднее чем за {cancel_deadline_hours} часов до начала тренировки"
        )

    booking.status = ExtraTrainingBookingStatus.CANCELED
    booking.canceled_at = now
    booking.cancellation_reason = data.cancellation_reason
    booking.is_active = False

    await db.commit()
    await db.refresh(booking)
    return booking



async def update_extra_training_booking_status(
    db: AsyncSession,
    current_user: User,
    booking_id: int,
    data: ExtraTrainingBookingStatusUpdate,
) -> ExtraTrainingBooking:
    booking = await _get_extra_training_booking_or_raise(db=db, booking_id=booking_id)

    club_id = _get_booking_club_id(booking)
    if club_id is None:
        raise ValueError("Не удалось определить клуб записи на дополнительную тренировку")

    ensure_user_can_read_club(current_user, club_id)

    if booking.status == ExtraTrainingBookingStatus.CANCELED:
        raise ValueError("Нельзя менять статус отменённой записи")

    if data.status == ExtraTrainingBookingStatus.CANCELED:
        raise ValueError("Для отмены записи используй отдельный endpoint отмены")

    booking.status = data.status

    if data.status in (
        ExtraTrainingBookingStatus.ATTENDED,
        ExtraTrainingBookingStatus.NO_SHOW,
    ):
        booking.is_active = False

    await db.commit()
    await db.refresh(booking)
    return booking



async def update_extra_training_slot_status(
    db: AsyncSession,
    current_user: User,
    slot_id: int,
    data: ExtraTrainingSlotStatusUpdate,
) -> ExtraTrainingSlot:
    slot = await _get_extra_training_slot_or_raise(db=db, slot_id=slot_id)

    club_id = _get_slot_club_id(slot)
    if club_id is None:
        raise ValueError("Не удалось определить клуб слота дополнительной тренировки")

    ensure_user_can_read_club(current_user, club_id)

    if data.status == ExtraTrainingSlotStatus.OPEN:
        if not slot.is_active:
            raise ValueError("Нельзя открыть неактивный слот")
        slot.status = ExtraTrainingSlotStatus.OPEN

    elif data.status == ExtraTrainingSlotStatus.CANCELED:
        slot.status = ExtraTrainingSlotStatus.CANCELED
        slot.is_active = False

    elif data.status == ExtraTrainingSlotStatus.COMPLETED:
        slot.status = ExtraTrainingSlotStatus.COMPLETED

    else:
        raise ValueError("Некорректный статус слота")

    await db.commit()
    await db.refresh(slot)
    return slot

