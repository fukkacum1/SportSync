from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr

from app.db.models.staff_membership import StaffRole
from app.db.models.staff_invitation import StaffInvitationStatus
from app.schemas.auth import AuthMembershipRead, AuthUserRead


class StaffInvitationCreate(BaseModel):
    club_id: int
    email: EmailStr
    role: StaffRole


class StaffInvitationRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    email: EmailStr
    role: str
    invited_by_staff_membership_id: int | None
    invited_by_full_name: str | None = None
    accepted_by_user_id: int | None
    accepted_by_full_name: str | None = None
    token: str
    invitation_link: str | None = None
    status: str
    expires_at: datetime
    accepted_at: datetime | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StaffInvitationPublicRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    email: EmailStr
    role: str
    status: str
    expires_at: datetime
    is_active: bool
    is_expired: bool
    can_be_accepted: bool


class StaffInvitationAcceptResponse(BaseModel):
    invitation: StaffInvitationRead
    membership: AuthMembershipRead
    user: AuthUserRead
