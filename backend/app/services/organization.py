from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.branch import Branch
from app.db.models.club import Club
from app.db.models.hall import Hall
from app.db.models.user import User
from app.schemas.organization import (
    BranchCreate,
    BranchRead,
    ClubCreate,
    ClubRead,
    HallCreate,
    HallRead,
)
from app.services.access import (
    ensure_user_can_manage_club,
    ensure_user_can_read_club,
    get_readable_club_ids,
)


def _serialize_club(club: Club) -> ClubRead:
    return ClubRead(
        id=club.id,
        name=club.name,
        description=club.description,
        contact_email=club.contact_email,
        contact_phone=club.contact_phone,
        timezone=club.timezone,
        is_active=club.is_active,
        created_at=club.created_at,
        updated_at=club.updated_at,
    )


def _serialize_branch(branch: Branch) -> BranchRead:
    return BranchRead(
        id=branch.id,
        club_id=branch.club_id,
        club_name=branch.club.name if branch.club is not None else None,
        name=branch.name,
        address=branch.address,
        working_hours=branch.working_hours,
        contact_phone=branch.contact_phone,
        is_active=branch.is_active,
        created_at=branch.created_at,
        updated_at=branch.updated_at,
    )


def _serialize_hall(hall: Hall) -> HallRead:
    branch = hall.branch
    club = branch.club if branch is not None else None

    return HallRead(
        id=hall.id,
        branch_id=hall.branch_id,
        branch_name=branch.name if branch is not None else None,
        club_id=club.id if club is not None else None,
        club_name=club.name if club is not None else None,
        name=hall.name,
        capacity=hall.capacity,
        description=hall.description,
        is_active=hall.is_active,
        created_at=hall.created_at,
        updated_at=hall.updated_at,
    )


async def _get_club_or_raise(db: AsyncSession, club_id: int) -> Club:
    result = await db.execute(
        select(Club).where(Club.id == club_id)
    )
    club = result.scalar_one_or_none()
    if club is None:
        raise ValueError("Клуб не найден")
    return club


async def _get_branch_or_raise(db: AsyncSession, branch_id: int) -> Branch:
    result = await db.execute(
        select(Branch)
        .options(selectinload(Branch.club))
        .where(Branch.id == branch_id)
    )
    branch = result.scalar_one_or_none()
    if branch is None:
        raise ValueError("Филиал не найден")
    return branch


async def _get_hall_or_raise(db: AsyncSession, hall_id: int) -> Hall:
    result = await db.execute(
        select(Hall)
        .options(selectinload(Hall.branch).selectinload(Branch.club))
        .where(Hall.id == hall_id)
    )
    hall = result.scalar_one_or_none()
    if hall is None:
        raise ValueError("Зал не найден")
    return hall


async def create_club(db: AsyncSession, data: ClubCreate) -> ClubRead:
    existing_result = await db.execute(
        select(Club).where(
            Club.name == data.name,
            Club.is_active.is_(True),
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Клуб с таким названием уже существует")

    club = Club(
        name=data.name,
        description=data.description,
        contact_email=data.contact_email,
        contact_phone=data.contact_phone,
        timezone=data.timezone,
    )
    db.add(club)
    await db.commit()
    await db.refresh(club)
    return _serialize_club(club)


async def list_clubs(
    db: AsyncSession,
    current_user: User,
    active_only: bool = True,
) -> list[ClubRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Club)
        .where(Club.id.in_(readable_club_ids))
        .order_by(Club.created_at.desc())
    )

    if active_only:
        stmt = stmt.where(Club.is_active.is_(True))

    result = await db.execute(stmt)
    clubs = result.scalars().all()
    return [_serialize_club(club) for club in clubs]


async def get_club_by_id(
    db: AsyncSession,
    current_user: User,
    club_id: int,
) -> ClubRead:
    ensure_user_can_read_club(current_user, club_id)
    club = await _get_club_or_raise(db=db, club_id=club_id)
    return _serialize_club(club)


async def create_branch(
    db: AsyncSession,
    current_user: User,
    data: BranchCreate,
) -> BranchRead:
    ensure_user_can_manage_club(current_user, data.club_id)
    club = await _get_club_or_raise(db=db, club_id=data.club_id)

    if not club.is_active:
        raise ValueError("Нельзя создать филиал для неактивного клуба")

    existing_result = await db.execute(
        select(Branch).where(
            Branch.club_id == data.club_id,
            Branch.name == data.name,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Филиал с таким названием уже существует в этом клубе")

    branch = Branch(
        club_id=data.club_id,
        name=data.name,
        address=data.address,
        working_hours=data.working_hours,
        contact_phone=data.contact_phone,
    )
    db.add(branch)
    await db.commit()
    branch = await _get_branch_or_raise(db=db, branch_id=branch.id)
    return _serialize_branch(branch)


async def list_branches(
    db: AsyncSession,
    current_user: User,
    club_id: int | None = None,
    active_only: bool = True,
) -> list[BranchRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Branch)
        .options(selectinload(Branch.club))
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(Branch.created_at.desc())
    )

    if club_id is not None:
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(Branch.club_id == club_id)

    if active_only:
        stmt = stmt.where(Branch.is_active.is_(True))

    result = await db.execute(stmt)
    branches = result.scalars().all()
    return [_serialize_branch(branch) for branch in branches]


async def get_branch_by_id(
    db: AsyncSession,
    current_user: User,
    branch_id: int,
) -> BranchRead:
    branch = await _get_branch_or_raise(db=db, branch_id=branch_id)
    ensure_user_can_read_club(current_user, branch.club_id)
    return _serialize_branch(branch)


async def create_hall(
    db: AsyncSession,
    current_user: User,
    data: HallCreate,
) -> HallRead:
    branch = await _get_branch_or_raise(db=db, branch_id=data.branch_id)
    ensure_user_can_manage_club(current_user, branch.club_id)

    if not branch.is_active:
        raise ValueError("Нельзя создать зал для неактивного филиала")

    existing_result = await db.execute(
        select(Hall).where(
            Hall.branch_id == data.branch_id,
            Hall.name == data.name,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Зал с таким названием уже существует в этом филиале")

    hall = Hall(
        branch_id=data.branch_id,
        name=data.name,
        capacity=data.capacity,
        description=data.description,
    )
    db.add(hall)
    await db.commit()
    hall = await _get_hall_or_raise(db=db, hall_id=hall.id)
    return _serialize_hall(hall)


async def list_halls(
    db: AsyncSession,
    current_user: User,
    branch_id: int | None = None,
    active_only: bool = True,
) -> list[HallRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Hall)
        .join(Hall.branch)
        .options(selectinload(Hall.branch).selectinload(Branch.club))
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(Hall.created_at.desc())
    )

    if branch_id is not None:
        branch = await _get_branch_or_raise(db=db, branch_id=branch_id)
        ensure_user_can_read_club(current_user, branch.club_id)
        stmt = stmt.where(Hall.branch_id == branch_id)

    if active_only:
        stmt = stmt.where(Hall.is_active.is_(True))

    result = await db.execute(stmt)
    halls = result.scalars().all()
    return [_serialize_hall(hall) for hall in halls]


async def get_hall_by_id(
    db: AsyncSession,
    current_user: User,
    hall_id: int,
) -> HallRead:
    hall = await _get_hall_or_raise(db=db, hall_id=hall_id)
    club_id = hall.branch.club_id if hall.branch is not None else None
    if club_id is None:
        raise ValueError("Не удалось определить клуб зала")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_hall(hall)
