from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.security import create_access_token, get_password_hash, verify_password
from app.db.models.club import Club
from app.db.models.staff_membership import StaffMembership, StaffRole
from app.db.models.user import User
from app.schemas.auth import (
    AuthCreateClubOnboardingRequest,
    AuthCreateClubOnboardingResponse,
    AuthLoginRequest,
    AuthMembershipRead,
    AuthRegisterRequest,
    AuthTokenRead,
    AuthUserRead,
)
from app.schemas.organization import ClubRead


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


def _serialize_membership(membership: StaffMembership) -> AuthMembershipRead:
    return AuthMembershipRead(
        id=membership.id,
        club_id=membership.club_id,
        club_name=membership.club.name if membership.club is not None else None,
        role=membership.role.value,
        is_active=membership.is_active,
    )


def serialize_auth_user(user: User) -> AuthUserRead:
    return AuthUserRead(
        id=user.id,
        email=user.email,
        full_name=user.full_name,
        phone=user.phone,
        is_active=user.is_active,
        created_at=user.created_at,
        updated_at=user.updated_at,
        staff_memberships=[
            _serialize_membership(item)
            for item in user.staff_memberships
        ],
    )


async def _get_user_by_email(
    db: AsyncSession,
    email: str,
) -> User | None:
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.staff_memberships).selectinload(StaffMembership.club)
        )
        .where(User.email == email)
    )
    return result.scalar_one_or_none()


async def get_auth_user_by_id(
    db: AsyncSession,
    user_id: int,
) -> User | None:
    result = await db.execute(
        select(User)
        .options(
            selectinload(User.staff_memberships).selectinload(StaffMembership.club)
        )
        .where(User.id == user_id)
    )
    return result.scalar_one_or_none()


async def register_user(
    db: AsyncSession,
    data: AuthRegisterRequest,
) -> AuthTokenRead:
    normalized_email = data.email.lower().strip()

    existing_user = await _get_user_by_email(db=db, email=normalized_email)
    if existing_user is not None:
        raise ValueError("Пользователь с таким email уже существует")

    user = User(
        email=normalized_email,
        hashed_password=get_password_hash(data.password),
        full_name=data.full_name,
        phone=data.phone,
    )
    db.add(user)
    await db.commit()

    user = await get_auth_user_by_id(db=db, user_id=user.id)
    token = create_access_token(user_id=user.id)

    return AuthTokenRead(
        access_token=token,
        user=serialize_auth_user(user),
    )


async def login_user(
    db: AsyncSession,
    data: AuthLoginRequest,
) -> AuthTokenRead:
    normalized_email = data.email.lower().strip()

    user = await _get_user_by_email(db=db, email=normalized_email)
    if user is None:
        raise ValueError("Неверный email или пароль")

    if not verify_password(data.password, user.hashed_password):
        raise ValueError("Неверный email или пароль")

    if not user.is_active:
        raise ValueError("Пользователь деактивирован")

    token = create_access_token(user_id=user.id)

    return AuthTokenRead(
        access_token=token,
        user=serialize_auth_user(user),
    )


async def create_club_for_current_user(
    db: AsyncSession,
    current_user: User,
    data: AuthCreateClubOnboardingRequest,
) -> AuthCreateClubOnboardingResponse:
    db_user = await get_auth_user_by_id(db=db, user_id=current_user.id)
    if db_user is None:
        raise ValueError("Пользователь не найден")

    active_memberships = [
        membership
        for membership in db_user.staff_memberships
        if membership.is_active
    ]
    if active_memberships:
        raise ValueError("У пользователя уже есть доступ к клубу. Onboarding уже завершен")

    existing_club_result = await db.execute(
        select(Club).where(
            Club.name == data.name,
            Club.is_active.is_(True),
        )
    )
    if existing_club_result.scalar_one_or_none() is not None:
        raise ValueError("Клуб с таким названием уже существует")

    club = Club(
        name=data.name,
        description=data.description,
        contact_email=data.contact_email,
        contact_phone=data.contact_phone,
        timezone=data.timezone,
    )
    db.add(club)
    await db.flush()

    membership = StaffMembership(
        user=db_user,
        club=club,
        role=StaffRole.OWNER,
    )
    db.add(membership)
    await db.flush()

    await db.commit()
    await db.refresh(club)

    updated_user = await get_auth_user_by_id(db=db, user_id=db_user.id)
    if updated_user is None:
        raise ValueError("Не удалось загрузить пользователя после onboarding")

    return AuthCreateClubOnboardingResponse(
        club=_serialize_club(club),
        membership=_serialize_membership(membership),
        user=serialize_auth_user(updated_user),
    )

