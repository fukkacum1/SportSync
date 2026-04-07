import secrets
from datetime import datetime, timedelta, timezone

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.orm import selectinload

from app.core.config import settings
from app.db.models.club import Club
from app.db.models.staff_invitation import StaffInvitation, StaffInvitationStatus
from app.db.models.staff_membership import StaffMembership, StaffRole
from app.db.models.user import User
from app.schemas.auth import AuthMembershipRead
from app.schemas.staff_invitation import (
    StaffInvitationAcceptResponse,
    StaffInvitationCreate,
    StaffInvitationPublicRead,
    StaffInvitationRead,
)
from app.services.auth import get_auth_user_by_id, serialize_auth_user


def _build_invitation_link(token: str) -> str | None:
    if not settings.FRONTEND_BASE_URL:
        return None
    return f"{settings.FRONTEND_BASE_URL.rstrip('/')}/invite/{token}"


def _serialize_membership(membership: StaffMembership) -> AuthMembershipRead:
    return AuthMembershipRead(
        id=membership.id,
        club_id=membership.club_id,
        club_name=membership.club.name if membership.club is not None else None,
        role=membership.role.value,
        is_active=membership.is_active,
    )


def _serialize_staff_invitation(invitation: StaffInvitation) -> StaffInvitationRead:
    invited_by_full_name = None
    if (
        invitation.invited_by_staff_membership is not None
        and invitation.invited_by_staff_membership.user is not None
    ):
        invited_by_full_name = invitation.invited_by_staff_membership.user.full_name

    accepted_by_full_name = None
    if invitation.accepted_by_user is not None:
        accepted_by_full_name = invitation.accepted_by_user.full_name

    return StaffInvitationRead(
        id=invitation.id,
        club_id=invitation.club_id,
        club_name=invitation.club.name if invitation.club is not None else None,
        email=invitation.email,
        role=invitation.role.value,
        invited_by_staff_membership_id=invitation.invited_by_staff_membership_id,
        invited_by_full_name=invited_by_full_name,
        accepted_by_user_id=invitation.accepted_by_user_id,
        accepted_by_full_name=accepted_by_full_name,
        token=invitation.token,
        invitation_link=_build_invitation_link(invitation.token),
        status=invitation.status.value,
        expires_at=invitation.expires_at,
        accepted_at=invitation.accepted_at,
        is_active=invitation.is_active,
        created_at=invitation.created_at,
        updated_at=invitation.updated_at,
    )


def _serialize_staff_invitation_public(
    invitation: StaffInvitation,
) -> StaffInvitationPublicRead:
    now = datetime.now(timezone.utc)
    is_expired = invitation.expires_at <= now
    can_be_accepted = (
        invitation.is_active
        and invitation.status == StaffInvitationStatus.PENDING
        and not is_expired
    )

    return StaffInvitationPublicRead(
        id=invitation.id,
        club_id=invitation.club_id,
        club_name=invitation.club.name if invitation.club is not None else None,
        email=invitation.email,
        role=invitation.role.value,
        status=invitation.status.value,
        expires_at=invitation.expires_at,
        is_active=invitation.is_active,
        is_expired=is_expired,
        can_be_accepted=can_be_accepted,
    )


async def _get_club_or_raise(db: AsyncSession, club_id: int) -> Club:
    result = await db.execute(
        select(Club).where(Club.id == club_id)
    )
    club = result.scalar_one_or_none()
    if club is None:
        raise ValueError("Клуб не найден")
    return club


async def _get_staff_invitation_or_raise(
    db: AsyncSession,
    invitation_id: int,
) -> StaffInvitation:
    result = await db.execute(
        select(StaffInvitation)
        .options(
            selectinload(StaffInvitation.club),
            selectinload(StaffInvitation.invited_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(StaffInvitation.accepted_by_user),
        )
        .where(StaffInvitation.id == invitation_id)
    )
    invitation = result.scalar_one_or_none()
    if invitation is None:
        raise ValueError("Приглашение не найдено")
    return invitation


async def _get_staff_invitation_by_token_or_raise(
    db: AsyncSession,
    token: str,
) -> StaffInvitation:
    result = await db.execute(
        select(StaffInvitation)
        .options(
            selectinload(StaffInvitation.club),
            selectinload(StaffInvitation.invited_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(StaffInvitation.accepted_by_user),
        )
        .where(StaffInvitation.token == token)
    )
    invitation = result.scalar_one_or_none()
    if invitation is None:
        raise ValueError("Приглашение не найдено")
    return invitation


def _get_manageable_membership_for_club(
    current_user: User,
    club_id: int,
) -> StaffMembership:
    membership = next(
        (
            item
            for item in current_user.staff_memberships
            if item.is_active
            and item.club_id == club_id
            and item.role in {StaffRole.OWNER, StaffRole.ADMIN}
        ),
        None,
    )
    if membership is None:
        raise ValueError("У вас нет прав для управления этим клубом")
    return membership


async def create_staff_invitation(
    db: AsyncSession,
    current_user: User,
    data: StaffInvitationCreate,
) -> StaffInvitationRead:
    club = await _get_club_or_raise(db=db, club_id=data.club_id)
    if not club.is_active:
        raise ValueError("Нельзя приглашать сотрудников в неактивный клуб")

    inviter_membership = _get_manageable_membership_for_club(
        current_user=current_user,
        club_id=data.club_id,
    )

    if data.role == StaffRole.OWNER:
        raise ValueError("Нельзя приглашать сотрудника с ролью owner")

    if inviter_membership.role == StaffRole.ADMIN and data.role != StaffRole.COACH:
        raise ValueError("Администратор может приглашать только тренеров")

    normalized_email = data.email.lower().strip()

    existing_user_result = await db.execute(
        select(User)
        .options(selectinload(User.staff_memberships))
        .where(User.email == normalized_email)
    )
    existing_user = existing_user_result.scalar_one_or_none()
    if existing_user is not None:
        already_member = next(
            (
                item
                for item in existing_user.staff_memberships
                if item.club_id == data.club_id and item.is_active
            ),
            None,
        )
        if already_member is not None:
            raise ValueError("Пользователь с этим email уже состоит в клубе")

    now = datetime.now(timezone.utc)

    pending_invitation_result = await db.execute(
        select(StaffInvitation).where(
            StaffInvitation.club_id == data.club_id,
            StaffInvitation.email == normalized_email,
            StaffInvitation.status == StaffInvitationStatus.PENDING,
            StaffInvitation.is_active.is_(True),
            StaffInvitation.expires_at > now,
        )
    )
    if pending_invitation_result.scalar_one_or_none() is not None:
        raise ValueError("Для этого email уже есть активное приглашение")

    invitation = StaffInvitation(
        club_id=data.club_id,
        email=normalized_email,
        role=data.role,
        invited_by_staff_membership_id=inviter_membership.id,
        token=secrets.token_urlsafe(32),
        status=StaffInvitationStatus.PENDING,
        expires_at=now + timedelta(days=settings.STAFF_INVITATION_EXPIRE_DAYS),
    )
    db.add(invitation)
    await db.commit()

    invitation = await _get_staff_invitation_or_raise(db=db, invitation_id=invitation.id)
    return _serialize_staff_invitation(invitation)


async def list_staff_invitations(
    db: AsyncSession,
    current_user: User,
    club_id: int | None = None,
    status: StaffInvitationStatus | None = None,
    active_only: bool = True,
) -> list[StaffInvitationRead]:
    manageable_club_ids = [
        item.club_id
        for item in current_user.staff_memberships
        if item.is_active and item.role in {StaffRole.OWNER, StaffRole.ADMIN}
    ]

    if not manageable_club_ids:
        raise ValueError("У вас нет прав для просмотра приглашений")

    stmt = (
        select(StaffInvitation)
        .options(
            selectinload(StaffInvitation.club),
            selectinload(StaffInvitation.invited_by_staff_membership).selectinload(StaffMembership.user),
            selectinload(StaffInvitation.accepted_by_user),
        )
        .where(StaffInvitation.club_id.in_(manageable_club_ids))
        .order_by(StaffInvitation.created_at.desc())
    )

    if club_id is not None:
        if club_id not in manageable_club_ids:
            raise ValueError("У вас нет доступа к приглашениям этого клуба")
        stmt = stmt.where(StaffInvitation.club_id == club_id)

    if status is not None:
        stmt = stmt.where(StaffInvitation.status == status)

    if active_only:
        stmt = stmt.where(StaffInvitation.is_active.is_(True))

    result = await db.execute(stmt)
    invitations = result.scalars().all()
    return [_serialize_staff_invitation(item) for item in invitations]


async def get_staff_invitation_by_id(
    db: AsyncSession,
    current_user: User,
    invitation_id: int,
) -> StaffInvitationRead:
    invitation = await _get_staff_invitation_or_raise(db=db, invitation_id=invitation_id)
    _get_manageable_membership_for_club(current_user=current_user, club_id=invitation.club_id)
    return _serialize_staff_invitation(invitation)


async def revoke_staff_invitation(
    db: AsyncSession,
    current_user: User,
    invitation_id: int,
) -> StaffInvitationRead:
    invitation = await _get_staff_invitation_or_raise(db=db, invitation_id=invitation_id)
    inviter_membership = _get_manageable_membership_for_club(
        current_user=current_user,
        club_id=invitation.club_id,
    )

    if invitation.status != StaffInvitationStatus.PENDING or not invitation.is_active:
        raise ValueError("Можно отозвать только активное ожидающее приглашение")

    if inviter_membership.role == StaffRole.ADMIN and invitation.role != StaffRole.COACH:
        raise ValueError("Администратор может отзывать только приглашения тренеров")

    invitation.status = StaffInvitationStatus.REVOKED
    invitation.is_active = False

    await db.commit()
    invitation = await _get_staff_invitation_or_raise(db=db, invitation_id=invitation.id)
    return _serialize_staff_invitation(invitation)


async def get_staff_invitation_by_token_public(
    db: AsyncSession,
    token: str,
) -> StaffInvitationPublicRead:
    invitation = await _get_staff_invitation_by_token_or_raise(db=db, token=token)
    return _serialize_staff_invitation_public(invitation)


async def accept_staff_invitation(
    db: AsyncSession,
    current_user: User,
    token: str,
) -> StaffInvitationAcceptResponse:
    invitation = await _get_staff_invitation_by_token_or_raise(db=db, token=token)
    now = datetime.now(timezone.utc)

    if invitation.expires_at <= now:
        invitation.status = StaffInvitationStatus.EXPIRED
        invitation.is_active = False
        await db.commit()
        raise ValueError("Срок действия приглашения истёк")

    if invitation.status != StaffInvitationStatus.PENDING or not invitation.is_active:
        raise ValueError("Приглашение недоступно для принятия")

    if invitation.email.lower().strip() != current_user.email.lower().strip():
        raise ValueError("Это приглашение создано для другого email")

    existing_membership_result = await db.execute(
        select(StaffMembership)
        .options(selectinload(StaffMembership.club))
        .where(
            StaffMembership.user_id == current_user.id,
            StaffMembership.club_id == invitation.club_id,
            StaffMembership.is_active.is_(True),
        )
    )
    existing_membership = existing_membership_result.scalar_one_or_none()
    if existing_membership is not None:
        raise ValueError("У пользователя уже есть доступ к этому клубу")

    membership = StaffMembership(
        user_id=current_user.id,
        club_id=invitation.club_id,
        role=invitation.role,
    )
    db.add(membership)
    await db.flush()

    invitation.accepted_by_user_id = current_user.id
    invitation.accepted_at = now
    invitation.status = StaffInvitationStatus.ACCEPTED
    invitation.is_active = False

    await db.commit()

    updated_invitation = await _get_staff_invitation_by_token_or_raise(db=db, token=token)
    updated_user = await get_auth_user_by_id(db=db, user_id=current_user.id)
    if updated_user is None:
        raise ValueError("Не удалось загрузить пользователя после принятия приглашения")

    membership_result = await db.execute(
        select(StaffMembership)
        .options(selectinload(StaffMembership.club))
        .where(StaffMembership.id == membership.id)
    )
    created_membership = membership_result.scalar_one()

    return StaffInvitationAcceptResponse(
        invitation=_serialize_staff_invitation(updated_invitation),
        membership=_serialize_membership(created_membership),
        user=serialize_auth_user(updated_user),
    )
