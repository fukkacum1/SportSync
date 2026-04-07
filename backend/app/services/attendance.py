from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload


from app.db.models.user import User
from app.services.access import (
    ensure_user_can_manage_club,
    ensure_user_can_read_club,
    get_readable_club_ids,
)
from app.db.models.direction import Direction
from app.db.models.branch import Branch
from app.db.models.attendance_record import AttendanceRecord, AttendanceStatus
from app.db.models.athlete import Athlete
from app.db.models.athlete_group_assignment import AthleteGroupAssignment
from app.db.models.group import Group
from app.db.models.staff_membership import StaffMembership
from app.db.models.training_session import TrainingSession, TrainingSessionStatus
from app.schemas.attendance import (
    AttendanceRecordCreate,
    AttendanceRecordRead,
    AttendanceRecordUpdate,
    AttendanceStatusRu,
    TrainingSessionRead,
    TrainingSessionStatusUpdate,
)



TRAINING_SESSION_STATUS_LABELS = {
    TrainingSessionStatus.PLANNED: "запланировано",
    TrainingSessionStatus.COMPLETED: "проведено",
    TrainingSessionStatus.CANCELED: "отменено",
}

ATTENDANCE_STATUS_RU_TO_DB = {
    AttendanceStatusRu.PRESENT: AttendanceStatus.PRESENT,
    AttendanceStatusRu.ABSENT: AttendanceStatus.ABSENT,
    AttendanceStatusRu.EXCUSED: AttendanceStatus.EXCUSED,
}

ATTENDANCE_STATUS_DB_TO_RU = {
    AttendanceStatus.PRESENT: AttendanceStatusRu.PRESENT,
    AttendanceStatus.ABSENT: AttendanceStatusRu.ABSENT,
    AttendanceStatus.EXCUSED: AttendanceStatusRu.EXCUSED,
}


def _serialize_training_session(session: TrainingSession) -> TrainingSessionRead:
    group_name = session.group.name if session.group is not None else None
    hall_name = session.hall.name if session.hall is not None else None

    coach_full_name = None
    if (
        session.conducted_by_staff_membership is not None
        and session.conducted_by_staff_membership.user is not None
    ):
        coach_full_name = session.conducted_by_staff_membership.user.full_name

    return TrainingSessionRead(
        id=session.id,
        group_id=session.group_id,
        group_name=group_name,
        hall_id=session.hall_id,
        hall_name=hall_name,
        conducted_by_staff_membership_id=session.conducted_by_staff_membership_id,
        coach_full_name=coach_full_name,
        session_date=session.session_date,
        start_time=session.start_time,
        end_time=session.end_time,
        activity_name=session.activity_name,
        notes=session.notes,
        status=session.status.value,
        status_label=TRAINING_SESSION_STATUS_LABELS[session.status],
        is_active=session.is_active,
        attendance_records_count=len(session.attendance_records),
        created_at=session.created_at,
        updated_at=session.updated_at,
    )




def _serialize_attendance_record(record: AttendanceRecord) -> AttendanceRecordRead:
    athlete_full_name = record.athlete.full_name if record.athlete is not None else None

    marked_by_staff_full_name = None
    if (
        record.marked_by_staff_membership is not None
        and record.marked_by_staff_membership.user is not None
    ):
        marked_by_staff_full_name = record.marked_by_staff_membership.user.full_name

    session_date = None
    activity_name = None
    if record.training_session is not None:
        session_date = record.training_session.session_date
        activity_name = record.training_session.activity_name

    return AttendanceRecordRead(
        id=record.id,
        training_session_id=record.training_session_id,
        session_date=session_date,
        activity_name=activity_name,
        athlete_id=record.athlete_id,
        athlete_full_name=athlete_full_name,
        marked_by_staff_membership_id=record.marked_by_staff_membership_id,
        marked_by_staff_full_name=marked_by_staff_full_name,
        status=ATTENDANCE_STATUS_DB_TO_RU[record.status],
        notes=record.notes,
        is_active=record.is_active,
        created_at=record.created_at,
        updated_at=record.updated_at,
    )


def _get_training_session_club_id(session: TrainingSession) -> int | None:
    if session.group is None or session.group.direction is None or session.group.direction.branch is None:
        return None
    return session.group.direction.branch.club_id


async def _get_training_session_or_raise(
    db: AsyncSession,
    session_id: int,
) -> TrainingSession:
    result = await db.execute(
        select(TrainingSession)
        .options(
            selectinload(TrainingSession.group)
            .selectinload(Group.direction)
            .selectinload(Direction.branch),
            selectinload(TrainingSession.hall),
            selectinload(TrainingSession.conducted_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(TrainingSession.attendance_records),
        )
        .where(TrainingSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise ValueError("Занятие не найдено")
    return session



    result = await db.execute(
        select(TrainingSession)
        .options(
            selectinload(TrainingSession.group)
            .selectinload(Direction.branch),
            selectinload(TrainingSession.hall),
            selectinload(TrainingSession.conducted_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(TrainingSession.attendance_records),
        )
        .where(TrainingSession.id == session_id)
    )
    session = result.scalar_one_or_none()
    if session is None:
        raise ValueError("Занятие не найдено")
    return session


async def _get_attendance_record_or_raise(
    db: AsyncSession,
    record_id: int,
) -> AttendanceRecord:
    result = await db.execute(
        select(AttendanceRecord)
        .options(
            selectinload(AttendanceRecord.training_session)
            .selectinload(TrainingSession.group)
            .selectinload(Group.direction)
            .selectinload(Direction.branch),
            selectinload(AttendanceRecord.athlete),
            selectinload(AttendanceRecord.marked_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(AttendanceRecord.id == record_id)
    )
    record = result.scalar_one_or_none()
    if record is None:
        raise ValueError("Запись посещаемости не найдена")
    return record


async def _get_athlete_or_raise(
    db: AsyncSession,
    athlete_id: int,
) -> Athlete:
    result = await db.execute(
        select(Athlete).where(Athlete.id == athlete_id)
    )
    athlete = result.scalar_one_or_none()
    if athlete is None:
        raise ValueError("Спортсмен не найден")
    return athlete


async def _get_staff_membership_or_raise(
    db: AsyncSession,
    staff_membership_id: int,
) -> StaffMembership:
    result = await db.execute(
        select(StaffMembership)
        .options(selectinload(StaffMembership.user))
        .where(StaffMembership.id == staff_membership_id)
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise ValueError("Сотрудник не найден")
    return membership


async def _ensure_athlete_assigned_to_session_group(
    db: AsyncSession,
    athlete_id: int,
    group_id: int,
    session_date,
) -> None:
    result = await db.execute(
        select(AthleteGroupAssignment).where(
            AthleteGroupAssignment.athlete_id == athlete_id,
            AthleteGroupAssignment.group_id == group_id,
            AthleteGroupAssignment.is_active.is_(True),
            AthleteGroupAssignment.start_date <= session_date,
            (
                (AthleteGroupAssignment.end_date.is_(None))
                | (AthleteGroupAssignment.end_date >= session_date)
            ),
        )
    )
    assignment = result.scalar_one_or_none()
    if assignment is None:
        raise ValueError("Спортсмен не привязан к группе этого занятия")


async def list_training_sessions(
    db: AsyncSession,
    current_user: User,
    group_id: int | None = None,
    status: TrainingSessionStatus | None = None,
    session_date_from=None,
    session_date_to=None,
    active_only: bool = True,
) -> list[TrainingSessionRead]:
    from app.db.models.branch import Branch
    from app.db.models.direction import Direction
    from app.db.models.group import Group

    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(TrainingSession)
        .join(TrainingSession.group)
        .join(Group.direction)
        .join(Direction.branch)
        .options(
            selectinload(TrainingSession.group).selectinload(Group.direction).selectinload(Direction.branch),
            selectinload(TrainingSession.hall),
            selectinload(TrainingSession.conducted_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(TrainingSession.attendance_records),
        )
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(TrainingSession.session_date.desc(), TrainingSession.start_time.desc())
    )

    if group_id is not None:
        group_result = await db.execute(
            select(Group)
            .options(selectinload(Group.direction).selectinload(Direction.branch))
            .where(Group.id == group_id)
        )
        group = group_result.scalar_one_or_none()
        if group is None:
            raise ValueError("Группа не найдена")

        club_id = group.direction.branch.club_id if group.direction and group.direction.branch else None
        if club_id is None:
            raise ValueError("Не удалось определить клуб группы")

        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(TrainingSession.group_id == group_id)

    if status is not None:
        stmt = stmt.where(TrainingSession.status == status)
    if session_date_from is not None:
        stmt = stmt.where(TrainingSession.session_date >= session_date_from)
    if session_date_to is not None:
        stmt = stmt.where(TrainingSession.session_date <= session_date_to)
    if active_only:
        stmt = stmt.where(TrainingSession.is_active.is_(True))

    result = await db.execute(stmt)
    sessions = result.scalars().all()
    return [_serialize_training_session(session) for session in sessions]



async def get_training_session_by_id(
    db: AsyncSession,
    current_user: User,
    session_id: int,
) -> TrainingSessionRead:
    session = await _get_training_session_or_raise(db=db, session_id=session_id)
    club_id = _get_training_session_club_id(session)
    if club_id is None:
        raise ValueError("Не удалось определить клуб занятия")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_training_session(session)

async def update_training_session_status(
    db: AsyncSession,
    current_user: User,
    session_id: int,
    data: TrainingSessionStatusUpdate,
) -> TrainingSessionRead:
    session = await _get_training_session_or_raise(db=db, session_id=session_id)

    club_id = _get_training_session_club_id(session)
    if club_id is None:
        raise ValueError("Не удалось определить клуб занятия")

    # Здесь оставляем доступ для coach тоже, потому что ему нужно закрывать занятие
    ensure_user_can_read_club(current_user, club_id)

    if data.status == TrainingSessionStatus.PLANNED:
        if not session.is_active:
            raise ValueError("Нельзя вернуть в работу неактивное занятие")
        session.status = TrainingSessionStatus.PLANNED

    elif data.status == TrainingSessionStatus.COMPLETED:
        session.status = TrainingSessionStatus.COMPLETED

    elif data.status == TrainingSessionStatus.CANCELED:
        session.status = TrainingSessionStatus.CANCELED

    else:
        raise ValueError("Некорректный статус занятия")

    await db.commit()
    await db.refresh(session)

    session = await _get_training_session_or_raise(db=db, session_id=session.id)
    return _serialize_training_session(session)


async def create_attendance_record(
    db: AsyncSession,
    current_user: User,
    data: AttendanceRecordCreate,
) -> AttendanceRecordRead:
    session = await _get_training_session_or_raise(db=db, session_id=data.training_session_id)
    athlete = await _get_athlete_or_raise(db=db, athlete_id=data.athlete_id)

    club_id = _get_training_session_club_id(session)
    if club_id is None:
        raise ValueError("Не удалось определить клуб занятия")

    ensure_user_can_read_club(current_user, club_id)

    if athlete.club_id != club_id:
        raise ValueError("Спортсмен и занятие должны относиться к одному клубу")

    if session.status == TrainingSessionStatus.CANCELED:
        raise ValueError("Нельзя отмечать посещаемость для отменённого занятия")

    await _ensure_athlete_assigned_to_session_group(
        db=db,
        athlete_id=data.athlete_id,
        group_id=session.group_id,
        session_date=session.session_date,
    )

    if data.marked_by_staff_membership_id is not None:
        membership = await _get_staff_membership_or_raise(
            db=db,
            staff_membership_id=data.marked_by_staff_membership_id,
        )
        if membership.club_id != club_id:
            raise ValueError("Сотрудник, отмечающий посещаемость, должен относиться к тому же клубу")

    existing_result = await db.execute(
        select(AttendanceRecord).where(
            AttendanceRecord.training_session_id == data.training_session_id,
            AttendanceRecord.athlete_id == data.athlete_id,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Для этого спортсмена посещаемость по занятию уже отмечена")

    record = AttendanceRecord(
        training_session_id=data.training_session_id,
        athlete_id=data.athlete_id,
        marked_by_staff_membership_id=data.marked_by_staff_membership_id,
        status=ATTENDANCE_STATUS_RU_TO_DB[data.status],
        notes=data.notes,
    )
    db.add(record)
    await db.commit()

    record = await _get_attendance_record_or_raise(db=db, record_id=record.id)
    return _serialize_attendance_record(record)



async def update_attendance_record(
    db: AsyncSession,
    current_user: User,
    record_id: int,
    data: AttendanceRecordUpdate,
) -> AttendanceRecordRead:
    record = await _get_attendance_record_or_raise(db=db, record_id=record_id)

    if record.training_session is None:
        raise ValueError("Не удалось определить занятие записи посещаемости")

    club_id = _get_training_session_club_id(record.training_session)
    if club_id is None:
        raise ValueError("Не удалось определить клуб записи посещаемости")

    ensure_user_can_manage_club(current_user, club_id)

    if record.training_session.status == TrainingSessionStatus.CANCELED:
        raise ValueError("Нельзя менять посещаемость у отменённого занятия")

    if data.marked_by_staff_membership_id is not None:
        membership = await _get_staff_membership_or_raise(
            db=db,
            staff_membership_id=data.marked_by_staff_membership_id,
        )
        if membership.club_id != club_id:
            raise ValueError("Сотрудник, отмечающий посещаемость, должен относиться к тому же клубу")
        record.marked_by_staff_membership_id = data.marked_by_staff_membership_id

    record.status = ATTENDANCE_STATUS_RU_TO_DB[data.status]
    record.notes = data.notes

    await db.commit()
    await db.refresh(record)
    record = await _get_attendance_record_or_raise(db=db, record_id=record.id)
    return _serialize_attendance_record(record)



async def get_attendance_record_by_id(
    db: AsyncSession,
    current_user: User,
    record_id: int,
) -> AttendanceRecordRead:
    record = await _get_attendance_record_or_raise(db=db, record_id=record_id)

    if record.training_session is None:
        raise ValueError("Не удалось определить занятие записи посещаемости")

    club_id = _get_training_session_club_id(record.training_session)
    if club_id is None:
        raise ValueError("Не удалось определить клуб записи посещаемости")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_attendance_record(record)



async def list_attendance_records(
    db: AsyncSession,
    current_user: User,
    training_session_id: int | None = None,
    athlete_id: int | None = None,
    group_id: int | None = None,
    active_only: bool = True,
) -> list[AttendanceRecordRead]:
    from app.db.models.branch import Branch
    from app.db.models.direction import Direction
    from app.db.models.group import Group

    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(AttendanceRecord)
        .join(AttendanceRecord.training_session)
        .join(TrainingSession.group)
        .join(Group.direction)
        .join(Direction.branch)
        .options(
            selectinload(AttendanceRecord.training_session),
            selectinload(AttendanceRecord.athlete),
            selectinload(AttendanceRecord.marked_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(AttendanceRecord.created_at.desc())
    )

    if training_session_id is not None:
        session = await _get_training_session_or_raise(db=db, session_id=training_session_id)
        club_id = _get_training_session_club_id(session)
        if club_id is None:
            raise ValueError("Не удалось определить клуб занятия")
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(AttendanceRecord.training_session_id == training_session_id)

    if athlete_id is not None:
        athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete_id)
        ensure_user_can_read_club(current_user, athlete.club_id)
        stmt = stmt.where(AttendanceRecord.athlete_id == athlete_id)

    if group_id is not None:
        group_result = await db.execute(
            select(Group)
            .options(selectinload(Group.direction).selectinload(Direction.branch))
            .where(Group.id == group_id)
        )
        group = group_result.scalar_one_or_none()
        if group is None:
            raise ValueError("Группа не найдена")

        club_id = group.direction.branch.club_id if group.direction and group.direction.branch else None
        if club_id is None:
            raise ValueError("Не удалось определить клуб группы")
        ensure_user_can_read_club(current_user, club_id)

        stmt = stmt.where(TrainingSession.group_id == group_id)

    if active_only:
        stmt = stmt.where(AttendanceRecord.is_active.is_(True))

    result = await db.execute(stmt)
    records = result.scalars().all()
    return [_serialize_attendance_record(record) for record in records]

