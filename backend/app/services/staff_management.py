from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.db.models.staff_membership import StaffMembership, StaffRole
from app.db.models.user import User
from app.schemas.staff_management import (
    StaffMembershipRead,
    StaffMembershipRoleUpdate,
)


ROLE_LABELS = {
    StaffRole.OWNER: "Руководитель",
    StaffRole.ADMIN: "Администратор",
    StaffRole.COACH: "Тренер",
}


def _serialize_staff_membership(membership: StaffMembership) -> StaffMembershipRead:
    return StaffMembershipRead(
        id=membership.id,
        user_id=membership.user_id,
        user_full_name=membership.user.full_name if membership.user is not None else None,
        user_email=membership.user.email if membership.user is not None else None,
        user_phone=membership.user.phone if membership.user is not None else None,
        club_id=membership.club_id,
        club_name=membership.club.name if membership.club is not None else None,
        role=membership.role.value,
        role_label=ROLE_LABELS[membership.role],
        is_active=membership.is_active,
        created_at=membership.created_at,
        updated_at=membership.updated_at,
    )


async def _get_staff_membership_or_raise(
    db: AsyncSession,
    membership_id: int,
) -> StaffMembership:
    result = await db.execute(
        select(StaffMembership)
        .options(
            selectinload(StaffMembership.user),
            selectinload(StaffMembership.club),
        )
        .where(StaffMembership.id == membership_id)
    )
    membership = result.scalar_one_or_none()
    if membership is None:
        raise ValueError("Сотрудник клуба не найден")
    return membership


def _get_current_manageable_membership(
    current_user: User,
    club_id: int,
    allowed_roles: set[StaffRole],
) -> StaffMembership:
    membership = next(
        (
            item
            for item in current_user.staff_memberships
            if item.is_active
            and item.club_id == club_id
            and item.role in allowed_roles
        ),
        None,
    )
    if membership is None:
        raise ValueError("У вас нет прав для управления сотрудниками этого клуба")
    return membership


async def list_staff_memberships(
    db: AsyncSession,
    current_user: User,
    club_id: int | None = None,
    role: StaffRole | None = None,
    active_only: bool = True,
) -> list[StaffMembershipRead]:
    manageable_club_ids = [
        item.club_id
        for item in current_user.staff_memberships
        if item.is_active and item.role in {StaffRole.OWNER, StaffRole.ADMIN}
    ]

    if not manageable_club_ids:
        raise ValueError("У вас нет прав для просмотра сотрудников")

    stmt = (
        select(StaffMembership)
        .options(
            selectinload(StaffMembership.user),
            selectinload(StaffMembership.club),
        )
        .where(StaffMembership.club_id.in_(manageable_club_ids))
        .order_by(StaffMembership.created_at.desc())
    )

    if club_id is not None:
        if club_id not in manageable_club_ids:
            raise ValueError("У вас нет доступа к сотрудникам этого клуба")
        stmt = stmt.where(StaffMembership.club_id == club_id)

    if role is not None:
        stmt = stmt.where(StaffMembership.role == role)

    if active_only:
        stmt = stmt.where(StaffMembership.is_active.is_(True))

    result = await db.execute(stmt)
    items = result.scalars().all()
    return [_serialize_staff_membership(item) for item in items]


async def get_staff_membership_by_id(
    db: AsyncSession,
    current_user: User,
    membership_id: int,
) -> StaffMembershipRead:
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership_id)
    _get_current_manageable_membership(
        current_user=current_user,
        club_id=membership.club_id,
        allowed_roles={StaffRole.OWNER, StaffRole.ADMIN},
    )
    return _serialize_staff_membership(membership)


async def update_staff_membership_role(
    db: AsyncSession,
    current_user: User,
    membership_id: int,
    data: StaffMembershipRoleUpdate,
) -> StaffMembershipRead:
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership_id)

    _get_current_manageable_membership(
        current_user=current_user,
        club_id=membership.club_id,
        allowed_roles={StaffRole.OWNER},
    )

    if membership.role == StaffRole.OWNER:
        raise ValueError("Нельзя менять роль руководителя клуба")

    if membership.user_id == current_user.id:
        raise ValueError("Нельзя менять собственную роль")

    if not membership.is_active:
        raise ValueError("Нельзя менять роль деактивированного сотрудника")

    if data.role == StaffRole.OWNER:
        raise ValueError("Нельзя назначить роль owner через этот endpoint")

    membership.role = data.role

    await db.commit()
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership.id)
    return _serialize_staff_membership(membership)


async def deactivate_staff_membership(
    db: AsyncSession,
    current_user: User,
    membership_id: int,
) -> StaffMembershipRead:
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership_id)

    _get_current_manageable_membership(
        current_user=current_user,
        club_id=membership.club_id,
        allowed_roles={StaffRole.OWNER},
    )

    if membership.role == StaffRole.OWNER:
        raise ValueError("Нельзя деактивировать руководителя клуба")

    if membership.user_id == current_user.id:
        raise ValueError("Нельзя деактивировать самого себя")

    if not membership.is_active:
        raise ValueError("Сотрудник уже деактивирован")

    membership.is_active = False

    await db.commit()
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership.id)
    return _serialize_staff_membership(membership)


async def activate_staff_membership(
    db: AsyncSession,
    current_user: User,
    membership_id: int,
) -> StaffMembershipRead:
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership_id)

    _get_current_manageable_membership(
        current_user=current_user,
        club_id=membership.club_id,
        allowed_roles={StaffRole.OWNER},
    )

    if membership.is_active:
        raise ValueError("Сотрудник уже активен")

    membership.is_active = True

    await db.commit()
    membership = await _get_staff_membership_or_raise(db=db, membership_id=membership.id)
    return _serialize_staff_membership(membership)
