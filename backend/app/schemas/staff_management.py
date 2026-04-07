from datetime import datetime

from pydantic import BaseModel, ConfigDict

from app.db.models.staff_membership import StaffRole


class StaffMembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    user_id: int
    user_full_name: str | None = None
    user_email: str | None = None
    user_phone: str | None = None
    club_id: int
    club_name: str | None = None
    role: str
    role_label: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class StaffMembershipRoleUpdate(BaseModel):
    role: StaffRole
