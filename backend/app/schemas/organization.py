from datetime import datetime

from pydantic import BaseModel, ConfigDict, Field


class ClubCreate(BaseModel):
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None
    contact_email: str | None = Field(default=None, max_length=255)
    contact_phone: str | None = Field(default=None, max_length=32)
    timezone: str = Field(default="Europe/Moscow", max_length=64)


class ClubRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    name: str
    description: str | None
    contact_email: str | None
    contact_phone: str | None
    timezone: str
    is_active: bool
    created_at: datetime
    updated_at: datetime


class BranchCreate(BaseModel):
    club_id: int
    name: str = Field(min_length=1, max_length=255)
    address: str = Field(min_length=1, max_length=255)
    working_hours: str | None = None
    contact_phone: str | None = Field(default=None, max_length=32)


class BranchRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    name: str
    address: str
    working_hours: str | None
    contact_phone: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class HallCreate(BaseModel):
    branch_id: int
    name: str = Field(min_length=1, max_length=255)
    capacity: int | None = Field(default=None, ge=1)
    description: str | None = None


class HallRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    branch_name: str | None = None
    club_id: int | None = None
    club_name: str | None = None
    name: str
    capacity: int | None
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
