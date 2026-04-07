import enum
from datetime import datetime
from decimal import Decimal

from sqlalchemy import Boolean, CheckConstraint, DateTime, Enum, ForeignKey, Numeric, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ExtraTrainingFormat(str, enum.Enum):
    INDIVIDUAL = "individual"
    GROUP = "group"


class ExtraTrainingSlotStatus(str, enum.Enum):
    OPEN = "open"
    CANCELED = "canceled"
    COMPLETED = "completed"


class ExtraTrainingSlot(Base):
    __tablename__ = "extra_training_slots"
    __table_args__ = (
        UniqueConstraint(
            "coach_staff_membership_id",
            "start_at",
            "end_at",
            name="uq_extra_training_slots_coach_exact_time",
        ),
        UniqueConstraint(
            "hall_id",
            "start_at",
            "end_at",
            name="uq_extra_training_slots_hall_exact_time",
        ),
        CheckConstraint(
            "end_at > start_at",
            name="ck_extra_training_slots_end_after_start",
        ),
        CheckConstraint(
            "capacity > 0",
            name="ck_extra_training_slots_capacity_positive",
        ),
        CheckConstraint(
            "price_amount IS NULL OR price_amount >= 0",
            name="ck_extra_training_slots_price_non_negative",
        ),
    )

    coach_staff_membership_id: Mapped[int] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    hall_id: Mapped[int] = mapped_column(
        ForeignKey("halls.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    start_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    end_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    format: Mapped[ExtraTrainingFormat] = mapped_column(
        Enum(ExtraTrainingFormat, name="extra_training_format"),
        nullable=False,
        default=ExtraTrainingFormat.INDIVIDUAL,
    )
    capacity: Mapped[int] = mapped_column(
        nullable=False,
        default=1,
    )
    activity_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="Дополнительная тренировка",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    price_amount: Mapped[Decimal | None] = mapped_column(
        Numeric(10, 2),
        nullable=True,
    )
    currency: Mapped[str] = mapped_column(
        String(3),
        nullable=False,
        default="RUB",
    )
    status: Mapped[ExtraTrainingSlotStatus] = mapped_column(
        Enum(ExtraTrainingSlotStatus, name="extra_training_slot_status"),
        nullable=False,
        default=ExtraTrainingSlotStatus.OPEN,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    coach_staff_membership: Mapped["StaffMembership"] = relationship(
        back_populates="extra_training_slots"
    )
    hall: Mapped["Hall"] = relationship(
        back_populates="extra_training_slots"
    )
    bookings: Mapped[list["ExtraTrainingBooking"]] = relationship(
        back_populates="extra_training_slot",
        cascade="all, delete-orphan",
    )
