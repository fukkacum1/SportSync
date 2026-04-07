from datetime import date
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.user import User
from app.services.access import (
    ensure_user_can_manage_club,
    ensure_user_can_read_club,
    get_readable_club_ids,
)
from app.db.models.athlete_document import AthleteDocument, AthleteDocumentType
from app.db.models.athlete_parent_link import AthleteParentLink
from app.db.models.parent import Parent
from app.db.models.athlete import Athlete
from app.db.models.athlete_group_assignment import AthleteGroupAssignment
from app.db.models.branch import Branch
from app.db.models.club import Club
from app.db.models.direction import Direction
from app.db.models.group import Group
from app.db.models.athlete_document import AthleteDocument
from app.db.models.staff_membership import StaffMembership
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


def _serialize_direction(direction: Direction) -> DirectionRead:
    branch = direction.branch
    club = branch.club if branch is not None else None

    return DirectionRead(
        id=direction.id,
        branch_id=direction.branch_id,
        branch_name=branch.name if branch is not None else None,
        club_id=club.id if club is not None else None,
        club_name=club.name if club is not None else None,
        name=direction.name,
        description=direction.description,
        is_active=direction.is_active,
        created_at=direction.created_at,
        updated_at=direction.updated_at,
    )


def _serialize_group(group: Group) -> GroupRead:
    direction = group.direction
    branch = direction.branch if direction is not None else None
    club = branch.club if branch is not None else None

    return GroupRead(
        id=group.id,
        direction_id=group.direction_id,
        direction_name=direction.name if direction is not None else None,
        branch_id=branch.id if branch is not None else None,
        branch_name=branch.name if branch is not None else None,
        club_id=club.id if club is not None else None,
        club_name=club.name if club is not None else None,
        name=group.name,
        min_age=group.min_age,
        max_age=group.max_age,
        capacity=group.capacity,
        description=group.description,
        is_active=group.is_active,
        created_at=group.created_at,
        updated_at=group.updated_at,
    )


def _serialize_athlete(athlete: Athlete) -> AthleteRead:
    club = athlete.club

    return AthleteRead(
        id=athlete.id,
        club_id=athlete.club_id,
        club_name=club.name if club is not None else None,
        full_name=athlete.full_name,
        birth_date=athlete.birth_date,
        notes=athlete.notes,
        is_active=athlete.is_active,
        created_at=athlete.created_at,
        updated_at=athlete.updated_at,
    )


def _serialize_athlete_group_assignment(
    assignment: AthleteGroupAssignment,
) -> AthleteGroupAssignmentRead:
    athlete = assignment.athlete
    group = assignment.group

    return AthleteGroupAssignmentRead(
        id=assignment.id,
        athlete_id=assignment.athlete_id,
        athlete_full_name=athlete.full_name if athlete is not None else None,
        group_id=assignment.group_id,
        group_name=group.name if group is not None else None,
        start_date=assignment.start_date,
        end_date=assignment.end_date,
        is_active=assignment.is_active,
        created_at=assignment.created_at,
        updated_at=assignment.updated_at,
    )


def _serialize_parent(parent: Parent) -> ParentRead:
    club = parent.club
    return ParentRead(
        id=parent.id,
        club_id=parent.club_id,
        club_name=club.name if club is not None else None,
        full_name=parent.full_name,
        phone=parent.phone,
        email=parent.email,
        notes=parent.notes,
        is_active=parent.is_active,
        created_at=parent.created_at,
        updated_at=parent.updated_at,
    )


def _serialize_athlete_parent_link(link: AthleteParentLink) -> AthleteParentLinkRead:
    return AthleteParentLinkRead(
        id=link.id,
        athlete_id=link.athlete_id,
        athlete_full_name=link.athlete.full_name if link.athlete is not None else None,
        parent_id=link.parent_id,
        parent_full_name=link.parent.full_name if link.parent is not None else None,
        relation=link.relation,
        is_primary=link.is_primary,
        is_emergency_contact=link.is_emergency_contact,
        created_at=link.created_at,
        updated_at=link.updated_at,
    )

def _serialize_athlete_document(document: AthleteDocument) -> AthleteDocumentRead:
    athlete_full_name = (
        document.athlete.full_name
        if document.athlete is not None
        else None
    )

    uploaded_by_staff_full_name = None
    if (
        document.uploaded_by_staff_membership is not None
        and document.uploaded_by_staff_membership.user is not None
    ):
        uploaded_by_staff_full_name = document.uploaded_by_staff_membership.user.full_name

    expires_in_days = None
    if document.expires_at is not None:
        expires_in_days = (document.expires_at - date.today()).days

    if document.expires_at is None:
        document_status = "no_expiry"
    elif expires_in_days is not None and expires_in_days < 0:
        document_status = "expired"
    elif expires_in_days is not None and expires_in_days <= 30:
        document_status = "expiring_soon"
    else:
        document_status = "valid"

    return AthleteDocumentRead(
        id=document.id,
        athlete_id=document.athlete_id,
        athlete_full_name=athlete_full_name,
        uploaded_by_staff_membership_id=document.uploaded_by_staff_membership_id,
        uploaded_by_staff_full_name=uploaded_by_staff_full_name,
        document_type=document.document_type,
        original_filename=document.original_filename,
        storage_key=document.storage_key,
        mime_type=document.mime_type,
        document_number=document.document_number,
        issue_date=document.issue_date,
        expires_at=document.expires_at,
        notes=document.notes,
        is_current=document.is_current,
        is_active=document.is_active,
        document_status=document_status,
        expires_in_days=expires_in_days,
        created_at=document.created_at,
        updated_at=document.updated_at,
    )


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


async def _get_direction_or_raise(db: AsyncSession, direction_id: int) -> Direction:
    result = await db.execute(
        select(Direction)
        .options(selectinload(Direction.branch).selectinload(Branch.club))
        .where(Direction.id == direction_id)
    )
    direction = result.scalar_one_or_none()
    if direction is None:
        raise ValueError("Направление не найдено")
    return direction


async def _get_group_or_raise(db: AsyncSession, group_id: int) -> Group:
    result = await db.execute(
        select(Group)
        .options(
            selectinload(Group.direction)
            .selectinload(Direction.branch)
            .selectinload(Branch.club)
        )
        .where(Group.id == group_id)
    )
    group = result.scalar_one_or_none()
    if group is None:
        raise ValueError("Группа не найдена")
    return group


async def _get_club_or_raise(db: AsyncSession, club_id: int) -> Club:
    result = await db.execute(
        select(Club).where(Club.id == club_id)
    )
    club = result.scalar_one_or_none()
    if club is None:
        raise ValueError("Клуб не найден")
    return club


async def _get_athlete_or_raise(db: AsyncSession, athlete_id: int) -> Athlete:
    result = await db.execute(
        select(Athlete)
        .options(selectinload(Athlete.club))
        .where(Athlete.id == athlete_id)
    )
    athlete = result.scalar_one_or_none()
    if athlete is None:
        raise ValueError("Спортсмен не найден")
    return athlete


async def _get_parent_or_raise(db: AsyncSession, parent_id: int) -> Parent:
    result = await db.execute(
        select(Parent).options(selectinload(Parent.club)).where(Parent.id == parent_id)
    )
    parent = result.scalar_one_or_none()
    if parent is None:
        raise ValueError("Родитель не найден")
    return parent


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


async def _get_athlete_document_or_raise(
    db: AsyncSession,
    document_id: int,
) -> AthleteDocument:
    result = await db.execute(
        select(AthleteDocument)
        .options(
            selectinload(AthleteDocument.athlete),
            selectinload(AthleteDocument.uploaded_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(AthleteDocument.id == document_id)
    )
    document = result.scalar_one_or_none()
    if document is None:
        raise ValueError("Документ спортсмена не найден")
    return document


async def create_direction(
    db: AsyncSession,
    current_user: User,
    data: DirectionCreate,
) -> DirectionRead:
    branch = await _get_branch_or_raise(db=db, branch_id=data.branch_id)
    ensure_user_can_manage_club(current_user, branch.club_id)

    if not branch.is_active:
        raise ValueError("Нельзя создать направление в неактивном филиале")

    existing_result = await db.execute(
        select(Direction).where(
            Direction.branch_id == data.branch_id,
            Direction.name == data.name,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Направление с таким названием уже существует в этом филиале")

    direction = Direction(
        branch_id=data.branch_id,
        name=data.name,
        description=data.description,
    )
    db.add(direction)
    await db.commit()
    direction = await _get_direction_or_raise(db=db, direction_id=direction.id)
    return _serialize_direction(direction)


async def list_directions(
    db: AsyncSession,
    current_user: User,
    branch_id: int | None = None,
    active_only: bool = True,
) -> list[DirectionRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Direction)
        .join(Direction.branch)
        .options(selectinload(Direction.branch).selectinload(Branch.club))
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(Direction.created_at.desc())
    )

    if branch_id is not None:
        branch = await _get_branch_or_raise(db=db, branch_id=branch_id)
        ensure_user_can_read_club(current_user, branch.club_id)
        stmt = stmt.where(Direction.branch_id == branch_id)

    if active_only:
        stmt = stmt.where(Direction.is_active.is_(True))

    result = await db.execute(stmt)
    directions = result.scalars().all()
    return [_serialize_direction(direction) for direction in directions]



async def get_direction_by_id(
    db: AsyncSession,
    current_user: User,
    direction_id: int,
) -> DirectionRead:
    direction = await _get_direction_or_raise(db=db, direction_id=direction_id)
    club_id = direction.branch.club_id if direction.branch is not None else None
    if club_id is None:
        raise ValueError("Не удалось определить клуб направления")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_direction(direction)



async def create_group(
    db: AsyncSession,
    current_user: User,
    data: GroupCreate,
) -> GroupRead:
    if data.max_age < data.min_age:
        raise ValueError("Максимальный возраст не может быть меньше минимального")

    direction = await _get_direction_or_raise(db=db, direction_id=data.direction_id)
    club_id = direction.branch.club_id if direction.branch is not None else None
    if club_id is None:
        raise ValueError("Не удалось определить клуб направления")

    ensure_user_can_manage_club(current_user, club_id)

    if not direction.is_active:
        raise ValueError("Нельзя создать группу в неактивном направлении")

    existing_result = await db.execute(
        select(Group).where(
            Group.direction_id == data.direction_id,
            Group.name == data.name,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Группа с таким названием уже существует в этом направлении")

    group = Group(
        direction_id=data.direction_id,
        name=data.name,
        min_age=data.min_age,
        max_age=data.max_age,
        capacity=data.capacity,
        description=data.description,
    )
    db.add(group)
    await db.commit()
    group = await _get_group_or_raise(db=db, group_id=group.id)
    return _serialize_group(group)


async def list_groups(
    db: AsyncSession,
    current_user: User,
    direction_id: int | None = None,
    active_only: bool = True,
) -> list[GroupRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Group)
        .join(Group.direction)
        .join(Direction.branch)
        .options(
            selectinload(Group.direction)
            .selectinload(Direction.branch)
            .selectinload(Branch.club)
        )
        .where(Branch.club_id.in_(readable_club_ids))
        .order_by(Group.created_at.desc())
    )

    if direction_id is not None:
        direction = await _get_direction_or_raise(db=db, direction_id=direction_id)
        club_id = direction.branch.club_id if direction.branch is not None else None
        if club_id is None:
            raise ValueError("Не удалось определить клуб направления")
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(Group.direction_id == direction_id)

    if active_only:
        stmt = stmt.where(Group.is_active.is_(True))

    result = await db.execute(stmt)
    groups = result.scalars().all()
    return [_serialize_group(group) for group in groups]



async def get_group_by_id(
    db: AsyncSession,
    current_user: User,
    group_id: int,
) -> GroupRead:
    group = await _get_group_or_raise(db=db, group_id=group_id)
    club_id = (
        group.direction.branch.club_id
        if group.direction is not None and group.direction.branch is not None
        else None
    )
    if club_id is None:
        raise ValueError("Не удалось определить клуб группы")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_group(group)



async def create_athlete(
    db: AsyncSession,
    current_user: User,
    data: AthleteCreate,
) -> AthleteRead:
    ensure_user_can_manage_club(current_user, data.club_id)
    club = await _get_club_or_raise(db=db, club_id=data.club_id)

    if not club.is_active:
        raise ValueError("Нельзя создать спортсмена в неактивном клубе")

    athlete = Athlete(
        club_id=data.club_id,
        full_name=data.full_name,
        birth_date=data.birth_date,
        notes=data.notes,
    )
    db.add(athlete)
    await db.commit()
    athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete.id)
    return _serialize_athlete(athlete)



async def list_athletes(
    db: AsyncSession,
    current_user: User,
    club_id: int | None = None,
    active_only: bool = True,
) -> list[AthleteRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Athlete)
        .options(selectinload(Athlete.club))
        .where(Athlete.club_id.in_(readable_club_ids))
        .order_by(Athlete.created_at.desc())
    )

    if club_id is not None:
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(Athlete.club_id == club_id)

    if active_only:
        stmt = stmt.where(Athlete.is_active.is_(True))

    result = await db.execute(stmt)
    athletes = result.scalars().all()
    return [_serialize_athlete(athlete) for athlete in athletes]



async def get_athlete_by_id(
    db: AsyncSession,
    current_user: User,
    athlete_id: int,
) -> AthleteRead:
    athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete_id)
    ensure_user_can_read_club(current_user, athlete.club_id)
    return _serialize_athlete(athlete)


async def create_athlete_group_assignment(
    db: AsyncSession,
    current_user: User,
    data: AthleteGroupAssignmentCreate,
) -> AthleteGroupAssignmentRead:
    athlete = await _get_athlete_or_raise(db=db, athlete_id=data.athlete_id)
    group = await _get_group_or_raise(db=db, group_id=data.group_id)

    group_club_id = (
        group.direction.branch.club.id
        if group.direction and group.direction.branch and group.direction.branch.club
        else None
    )
    if group_club_id != athlete.club_id:
        raise ValueError("Спортсмен и группа должны относиться к одному клубу")

    if group_club_id is None:
        raise ValueError("Не удалось определить клуб группы")

    ensure_user_can_manage_club(current_user, group_club_id)

    active_assignment_result = await db.execute(
        select(AthleteGroupAssignment)
        .options(
            selectinload(AthleteGroupAssignment.athlete),
            selectinload(AthleteGroupAssignment.group),
        )
        .where(
            AthleteGroupAssignment.athlete_id == data.athlete_id,
            AthleteGroupAssignment.is_active.is_(True),
        )
    )
    active_assignment = active_assignment_result.scalar_one_or_none()

    if active_assignment is not None:
        if active_assignment.group_id == data.group_id:
            raise ValueError("Спортсмен уже состоит в этой группе")
        raise ValueError("У спортсмена уже есть активная группа. Сначала закрой текущую привязку")

    assignment = AthleteGroupAssignment(
        athlete_id=data.athlete_id,
        group_id=data.group_id,
        start_date=data.start_date,
    )
    db.add(assignment)
    await db.commit()

    result = await db.execute(
        select(AthleteGroupAssignment)
        .options(
            selectinload(AthleteGroupAssignment.athlete),
            selectinload(AthleteGroupAssignment.group),
        )
        .where(AthleteGroupAssignment.id == assignment.id)
    )
    assignment = result.scalar_one()
    return _serialize_athlete_group_assignment(assignment)


async def list_athlete_group_assignments(
    db: AsyncSession,
    current_user: User,
    athlete_id: int | None = None,
    group_id: int | None = None,
    active_only: bool = True,
) -> list[AthleteGroupAssignmentRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(AthleteGroupAssignment)
        .join(AthleteGroupAssignment.athlete)
        .options(
            selectinload(AthleteGroupAssignment.athlete),
            selectinload(AthleteGroupAssignment.group),
        )
        .where(Athlete.club_id.in_(readable_club_ids))
        .order_by(AthleteGroupAssignment.created_at.desc())
    )

    if athlete_id is not None:
        athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete_id)
        ensure_user_can_read_club(current_user, athlete.club_id)
        stmt = stmt.where(AthleteGroupAssignment.athlete_id == athlete_id)

    if group_id is not None:
        group = await _get_group_or_raise(db=db, group_id=group_id)
        club_id = (
            group.direction.branch.club_id
            if group.direction is not None and group.direction.branch is not None
            else None
        )
        if club_id is None:
            raise ValueError("Не удалось определить клуб группы")
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(AthleteGroupAssignment.group_id == group_id)

    if active_only:
        stmt = stmt.where(AthleteGroupAssignment.is_active.is_(True))

    result = await db.execute(stmt)
    assignments = result.scalars().all()
    return [_serialize_athlete_group_assignment(item) for item in assignments]



async def create_parent(
    db: AsyncSession,
    current_user: User,
    data: ParentCreate,
) -> ParentRead:
    ensure_user_can_manage_club(current_user, data.club_id)
    club = await _get_club_or_raise(db=db, club_id=data.club_id)

    if not club.is_active:
        raise ValueError("Нельзя создать родителя в неактивном клубе")

    existing_result = await db.execute(
        select(Parent).where(
            Parent.club_id == data.club_id,
            Parent.phone == data.phone,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Родитель с таким телефоном уже существует в этом клубе")

    parent = Parent(
        club_id=data.club_id,
        full_name=data.full_name,
        phone=data.phone,
        email=data.email,
        notes=data.notes,
    )
    db.add(parent)
    await db.commit()
    parent = await _get_parent_or_raise(db=db, parent_id=parent.id)
    return _serialize_parent(parent)


async def list_parents(
    db: AsyncSession,
    current_user: User,
    club_id: int | None = None,
    active_only: bool = True,
) -> list[ParentRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(Parent)
        .options(selectinload(Parent.club))
        .where(Parent.club_id.in_(readable_club_ids))
        .order_by(Parent.created_at.desc())
    )

    if club_id is not None:
        ensure_user_can_read_club(current_user, club_id)
        stmt = stmt.where(Parent.club_id == club_id)

    if active_only:
        stmt = stmt.where(Parent.is_active.is_(True))

    result = await db.execute(stmt)
    return [_serialize_parent(item) for item in result.scalars().all()]


async def get_parent_by_id(
    db: AsyncSession,
    current_user: User,
    parent_id: int,
) -> ParentRead:
    parent = await _get_parent_or_raise(db=db, parent_id=parent_id)
    ensure_user_can_read_club(current_user, parent.club_id)
    return _serialize_parent(parent)


async def create_athlete_parent_link(
    db: AsyncSession,
    current_user: User,
    data: AthleteParentLinkCreate,
) -> AthleteParentLinkRead:
    athlete = await _get_athlete_or_raise(db=db, athlete_id=data.athlete_id)
    parent = await _get_parent_or_raise(db=db, parent_id=data.parent_id)

    if athlete.club_id != parent.club_id:
        raise ValueError("Родитель и спортсмен должны относиться к одному клубу")

    ensure_user_can_manage_club(current_user, athlete.club_id)

    existing_result = await db.execute(
        select(AthleteParentLink).where(
            AthleteParentLink.athlete_id == data.athlete_id,
            AthleteParentLink.parent_id == data.parent_id,
        )
    )
    if existing_result.scalar_one_or_none() is not None:
        raise ValueError("Этот родитель уже привязан к спортсмену")

    if data.is_primary:
        primary_result = await db.execute(
            select(AthleteParentLink).where(
                AthleteParentLink.athlete_id == data.athlete_id,
                AthleteParentLink.is_primary.is_(True),
            )
        )
        if primary_result.scalar_one_or_none() is not None:
            raise ValueError("У спортсмена уже есть основной родитель")

    link = AthleteParentLink(
        athlete_id=data.athlete_id,
        parent_id=data.parent_id,
        relation=data.relation,
        is_primary=data.is_primary,
        is_emergency_contact=data.is_emergency_contact,
    )
    db.add(link)
    await db.commit()

    result = await db.execute(
        select(AthleteParentLink)
        .options(
            selectinload(AthleteParentLink.athlete),
            selectinload(AthleteParentLink.parent),
        )
        .where(AthleteParentLink.id == link.id)
    )
    return _serialize_athlete_parent_link(result.scalar_one())



async def list_athlete_parent_links(
    db: AsyncSession,
    current_user: User,
    athlete_id: int | None = None,
    parent_id: int | None = None,
) -> list[AthleteParentLinkRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(AthleteParentLink)
        .join(AthleteParentLink.athlete)
        .options(
            selectinload(AthleteParentLink.athlete),
            selectinload(AthleteParentLink.parent),
        )
        .where(Athlete.club_id.in_(readable_club_ids))
        .order_by(AthleteParentLink.created_at.desc())
    )

    if athlete_id is not None:
        athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete_id)
        ensure_user_can_read_club(current_user, athlete.club_id)
        stmt = stmt.where(AthleteParentLink.athlete_id == athlete_id)

    if parent_id is not None:
        parent = await _get_parent_or_raise(db=db, parent_id=parent_id)
        ensure_user_can_read_club(current_user, parent.club_id)
        stmt = stmt.where(AthleteParentLink.parent_id == parent_id)

    result = await db.execute(stmt)
    return [_serialize_athlete_parent_link(item) for item in result.scalars().all()]



async def create_athlete_document(
    db: AsyncSession,
    current_user: User,
    data: AthleteDocumentCreate,
) -> AthleteDocumentRead:
    athlete = await _get_athlete_or_raise(db=db, athlete_id=data.athlete_id)
    ensure_user_can_manage_club(current_user, athlete.club_id)

    if data.issue_date is not None and data.expires_at is not None:
        if data.expires_at < data.issue_date:
            raise ValueError("Дата окончания действия не может быть раньше даты выдачи")

    if data.uploaded_by_staff_membership_id is not None:
        membership = await _get_staff_membership_or_raise(
            db=db,
            staff_membership_id=data.uploaded_by_staff_membership_id,
        )
        if membership.club_id != athlete.club_id:
            raise ValueError("Сотрудник и спортсмен должны относиться к одному клубу")

    if data.is_current:
        result = await db.execute(
            select(AthleteDocument).where(
                AthleteDocument.athlete_id == data.athlete_id,
                AthleteDocument.document_type == data.document_type,
                AthleteDocument.is_current.is_(True),
            )
        )
        current_documents = result.scalars().all()
        for item in current_documents:
            item.is_current = False

    document = AthleteDocument(
        athlete_id=data.athlete_id,
        uploaded_by_staff_membership_id=data.uploaded_by_staff_membership_id,
        document_type=data.document_type,
        original_filename=data.original_filename,
        storage_key=data.storage_key,
        mime_type=data.mime_type,
        document_number=data.document_number,
        issue_date=data.issue_date,
        expires_at=data.expires_at,
        notes=data.notes,
        is_current=data.is_current,
    )
    db.add(document)
    await db.commit()

    document = await _get_athlete_document_or_raise(db=db, document_id=document.id)
    return _serialize_athlete_document(document)



async def list_athlete_documents(
    db: AsyncSession,
    current_user: User,
    athlete_id: int | None = None,
    document_type: AthleteDocumentType | None = None,
    current_only: bool = False,
    expired_only: bool = False,
    expiring_in_days: int | None = None,
) -> list[AthleteDocumentRead]:
    readable_club_ids = get_readable_club_ids(current_user)
    if not readable_club_ids:
        return []

    stmt = (
        select(AthleteDocument)
        .join(AthleteDocument.athlete)
        .options(
            selectinload(AthleteDocument.athlete),
            selectinload(AthleteDocument.uploaded_by_staff_membership).selectinload(StaffMembership.user),
        )
        .where(Athlete.club_id.in_(readable_club_ids))
        .order_by(AthleteDocument.created_at.desc())
    )

    if athlete_id is not None:
        athlete = await _get_athlete_or_raise(db=db, athlete_id=athlete_id)
        ensure_user_can_read_club(current_user, athlete.club_id)
        stmt = stmt.where(AthleteDocument.athlete_id == athlete_id)

    if document_type is not None:
        stmt = stmt.where(AthleteDocument.document_type == document_type)

    if current_only:
        stmt = stmt.where(AthleteDocument.is_current.is_(True))

    stmt = stmt.where(AthleteDocument.is_active.is_(True))

    result = await db.execute(stmt)
    documents = result.scalars().all()

    items: list[AthleteDocumentRead] = []
    for document in documents:
        item = _serialize_athlete_document(document)

        if expired_only and item.document_status != "expired":
            continue

        if expiring_in_days is not None:
            if item.expires_in_days is None:
                continue
            if item.expires_in_days < 0:
                continue
            if item.expires_in_days > expiring_in_days:
                continue

        items.append(item)

    return items



async def get_athlete_document_by_id(
    db: AsyncSession,
    current_user: User,
    document_id: int,
) -> AthleteDocumentRead:
    document = await _get_athlete_document_or_raise(db=db, document_id=document_id)

    club_id = document.athlete.club_id if document.athlete is not None else None
    if club_id is None:
        raise ValueError("Не удалось определить клуб документа")

    ensure_user_can_read_club(current_user, club_id)
    return _serialize_athlete_document(document)

