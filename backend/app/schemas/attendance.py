from datetime import date, datetime, time
from enum import Enum

from pydantic import BaseModel, ConfigDict, Field
from app.db.models.training_session import TrainingSessionStatus


class AttendanceStatusRu(str, Enum):
    PRESENT = "присутствовал"
    ABSENT = "отсутствовал"
    EXCUSED = "уважительная причина"


class TrainingSessionRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    group_id: int
    group_name: str | None = None
    hall_id: int | None = None
    hall_name: str | None = None
    conducted_by_staff_membership_id: int | None = None
    coach_full_name: str | None = None
    session_date: date
    start_time: time
    end_time: time
    activity_name: str
    notes: str | None
    status: str
    status_label: str
    is_active: bool
    attendance_records_count: int = 0
    created_at: datetime
    updated_at: datetime

class TrainingSessionStatusUpdate(BaseModel):
    status: TrainingSessionStatus


class AttendanceRecordCreate(BaseModel):
    training_session_id: int
    athlete_id: int
    marked_by_staff_membership_id: int | None = None
    status: AttendanceStatusRu
    notes: str | None = None


class AttendanceRecordUpdate(BaseModel):
    status: AttendanceStatusRu
    marked_by_staff_membership_id: int | None = None
    notes: str | None = None


class AttendanceRecordRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    training_session_id: int
    session_date: date | None = None
    activity_name: str | None = None
    athlete_id: int
    athlete_full_name: str | None = None
    marked_by_staff_membership_id: int | None = None
    marked_by_staff_full_name: str | None = None
    status: AttendanceStatusRu
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime
