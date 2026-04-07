from datetime import date, datetime

from pydantic import BaseModel, ConfigDict, Field

from app.db.models.athlete_document import AthleteDocumentType
from app.db.models.athlete_parent_link import ParentRelationType



class DirectionCreate(BaseModel):
    branch_id: int
    name: str = Field(min_length=1, max_length=255)
    description: str | None = None


class DirectionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    branch_id: int
    branch_name: str | None = None
    club_id: int | None = None
    club_name: str | None = None
    name: str
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class GroupCreate(BaseModel):
    direction_id: int
    name: str = Field(min_length=1, max_length=255)
    min_age: int = Field(ge=0)
    max_age: int = Field(ge=0)
    capacity: int = Field(ge=1)
    description: str | None = None


class GroupRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    direction_id: int
    direction_name: str | None = None
    branch_id: int | None = None
    branch_name: str | None = None
    club_id: int | None = None
    club_name: str | None = None
    name: str
    min_age: int
    max_age: int
    capacity: int
    description: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AthleteCreate(BaseModel):
    club_id: int
    full_name: str = Field(min_length=1, max_length=255)
    birth_date: date
    notes: str | None = None


class AthleteRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    full_name: str
    birth_date: date
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AthleteGroupAssignmentCreate(BaseModel):
    athlete_id: int
    group_id: int
    start_date: date


class AthleteGroupAssignmentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    athlete_full_name: str | None = None
    group_id: int
    group_name: str | None = None
    start_date: date
    end_date: date | None
    is_active: bool
    created_at: datetime
    updated_at: datetime

class ParentCreate(BaseModel):
    club_id: int
    full_name: str = Field(min_length=1, max_length=255)
    phone: str = Field(min_length=1, max_length=32)
    email: str | None = Field(default=None, max_length=255)
    notes: str | None = None


class ParentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    club_id: int
    club_name: str | None = None
    full_name: str
    phone: str
    email: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class AthleteParentLinkCreate(BaseModel):
    athlete_id: int
    parent_id: int
    relation: ParentRelationType = ParentRelationType.GUARDIAN
    is_primary: bool = False
    is_emergency_contact: bool = True


class AthleteParentLinkRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    athlete_full_name: str | None = None
    parent_id: int
    parent_full_name: str | None = None
    relation: ParentRelationType
    is_primary: bool
    is_emergency_contact: bool
    created_at: datetime
    updated_at: datetime


class AthleteDocumentCreate(BaseModel):
    athlete_id: int
    uploaded_by_staff_membership_id: int | None = None
    document_type: AthleteDocumentType
    original_filename: str = Field(min_length=1, max_length=255)
    storage_key: str = Field(min_length=1, max_length=512)
    mime_type: str | None = Field(default=None, max_length=128)
    document_number: str | None = Field(default=None, max_length=128)
    issue_date: date | None = None
    expires_at: date | None = None
    notes: str | None = None
    is_current: bool = True


class AthleteDocumentRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    athlete_id: int
    athlete_full_name: str | None = None
    uploaded_by_staff_membership_id: int | None
    uploaded_by_staff_full_name: str | None = None
    document_type: AthleteDocumentType
    original_filename: str
    storage_key: str
    mime_type: str | None
    document_number: str | None
    issue_date: date | None
    expires_at: date | None
    notes: str | None
    is_current: bool
    is_active: bool
    document_status: str
    expires_in_days: int | None = None
    created_at: datetime
    updated_at: datetime
