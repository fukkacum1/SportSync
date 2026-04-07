from datetime import datetime

from pydantic import BaseModel, ConfigDict, EmailStr, Field

from app.schemas.organization import ClubRead


class AuthRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=1, max_length=255)
    phone: str | None = Field(default=None, max_length=32)


class AuthLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)


class AuthMembershipRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    role: str
    is_active: bool


class AuthUserRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    email: EmailStr
    full_name: str
    phone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
    staff_memberships: list[AuthMembershipRead] = Field(default_factory=list)


class AuthTokenRead(BaseModel):
    access_token: str
    token_type: str = "bearer"
    user: AuthUserRead


class AuthCreateClubOnboardingRequest(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    contact_email: str | None = Field(default=None, max_length=255)
    contact_phone: str | None = Field(default=None, max_length=32)
    timezone: str = Field(default="Europe/Moscow", max_length=64)


class AuthCreateClubOnboardingResponse(BaseModel):
    club: ClubRead
    membership: AuthMembershipRead
    user: AuthUserRead
