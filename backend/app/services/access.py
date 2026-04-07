from app.db.models.staff_membership import StaffRole
from app.db.models.user import User


READABLE_CLUB_ROLES = {StaffRole.OWNER, StaffRole.ADMIN, StaffRole.COACH}
MANAGEABLE_CLUB_ROLES = {StaffRole.OWNER, StaffRole.ADMIN}


def _get_club_ids(user: User, allowed_roles: set[StaffRole]) -> list[int]:
    return list(
        {
            membership.club_id
            for membership in user.staff_memberships
            if membership.is_active and membership.role in allowed_roles
        }
    )


def get_readable_club_ids(user: User) -> list[int]:
    return _get_club_ids(user, READABLE_CLUB_ROLES)


def get_manageable_club_ids(user: User) -> list[int]:
    return _get_club_ids(user, MANAGEABLE_CLUB_ROLES)


def ensure_user_can_read_club(user: User, club_id: int) -> None:
    if club_id not in get_readable_club_ids(user):
        raise ValueError("У вас нет доступа к этому клубу")


def ensure_user_can_manage_club(user: User, club_id: int) -> None:
    if club_id not in get_manageable_club_ids(user):
        raise ValueError("У вас нет прав для управления этим клубом")
