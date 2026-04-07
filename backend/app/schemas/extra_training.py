from datetime import datetime
from decimal import Decimal

from pydantic import BaseModel, ConfigDict, Field, model_validator

from app.db.models.extra_training_booking import ExtraTrainingBookingStatus
from app.db.models.extra_training_slot import ExtraTrainingFormat, ExtraTrainingSlotStatus


class ExtraTrainingSlotCreate(BaseModel):
    coach_staff_membership_id: int
    hall_id: int
    start_at: datetime
    end_at: datetime
    format: ExtraTrainingFormat = ExtraTrainingFormat.INDIVIDUAL
    capacity: int = Field(default=1, ge=1)
    activity_name: str = Field(default="Дополнительная тренировка", min_length=1, max_length=255)
    description: str | None = None
    price_amount: Decimal | None = Field(default=None, ge=0)
    currency: str = Field(default="RUB", min_length=3, max_length=3)

    @model_validator(mode="after")
    def validate_slot_data(self):
        if self.end_at <= self.start_at:
            raise ValueError("Время окончания должно быть больше времени начала")

        if self.format == ExtraTrainingFormat.INDIVIDUAL and self.capacity != 1:
            raise ValueError("Для индивидуальной тренировки capacity должно быть равно 1")

        return self


class ExtraTrainingSlotRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    coach_staff_membership_id: int
    coach_full_name: str | None = None
    hall_id: int
    hall_name: str | None = None
    branch_id: int | None = None
    branch_name: str | None = None
    start_at: datetime
    end_at: datetime
    format: ExtraTrainingFormat
    capacity: int
    activity_name: str
    description: str | None
    price_amount: Decimal | None
    currency: str
    status: ExtraTrainingSlotStatus
    is_active: bool
    booked_places: int = 0
    available_places: int = 0
    is_bookable: bool = False
    created_at: datetime
    updated_at: datetime



class ExtraTrainingBookingCreate(BaseModel):
    extra_training_slot_id: int
    athlete_id: int
    booked_by_parent_id: int | None = None
    booked_by_staff_membership_id: int | None = None
    notes: str | None = None

    @model_validator(mode="after")
    def validate_booking_source(self):
        if self.booked_by_parent_id is None and self.booked_by_staff_membership_id is None:
            raise ValueError("Нужно указать, кто создал запись: родитель или сотрудник")

        if self.booked_by_parent_id is not None and self.booked_by_staff_membership_id is not None:
            raise ValueError("Запись должна быть создана либо родителем, либо сотрудником")

        return self


class ExtraTrainingBookingRead(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: int
    extra_training_slot_id: int
    athlete_id: int
    athlete_full_name: str | None = None
    booked_by_parent_id: int | None
    booked_by_parent_full_name: str | None = None
    booked_by_staff_membership_id: int | None
    booked_by_staff_full_name: str | None = None
    status: ExtraTrainingBookingStatus
    slot_start_at: datetime | None = None
    slot_end_at: datetime | None = None
    slot_activity_name: str | None = None
    booked_at: datetime
    canceled_at: datetime | None
    cancellation_reason: str | None
    notes: str | None
    is_active: bool
    created_at: datetime
    updated_at: datetime


class ExtraTrainingBookingCancel(BaseModel):
    cancellation_reason: str | None = Field(default=None, max_length=1000)


class ExtraTrainingBookingStatusUpdate(BaseModel):
    status: ExtraTrainingBookingStatus


class ExtraTrainingSlotStatusUpdate(BaseModel):
    status: ExtraTrainingSlotStatus
