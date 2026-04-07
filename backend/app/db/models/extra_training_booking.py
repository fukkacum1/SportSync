import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, Text, UniqueConstraint, func
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ExtraTrainingBookingStatus(str, enum.Enum):
    BOOKED = "booked"
    CANCELED = "canceled"
    ATTENDED = "attended"
    NO_SHOW = "no_show"


class ExtraTrainingBooking(Base):
    __tablename__ = "extra_training_bookings"
    __table_args__ = (
        UniqueConstraint(
            "extra_training_slot_id",
            "athlete_id",
            name="uq_extra_training_bookings_slot_athlete",
        ),
    )

    extra_training_slot_id: Mapped[int] = mapped_column(
        ForeignKey("extra_training_slots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    athlete_id: Mapped[int] = mapped_column(
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    booked_by_parent_id: Mapped[int | None] = mapped_column(
        ForeignKey("parents.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    booked_by_staff_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[ExtraTrainingBookingStatus] = mapped_column(
        Enum(ExtraTrainingBookingStatus, name="extra_training_booking_status"),
        nullable=False,
        default=ExtraTrainingBookingStatus.BOOKED,
    )
    booked_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        server_default=func.now(),
        nullable=False,
    )
    canceled_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    cancellation_reason: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    extra_training_slot: Mapped["ExtraTrainingSlot"] = relationship(
        back_populates="bookings"
    )
    athlete: Mapped["Athlete"] = relationship(
        back_populates="extra_training_bookings"
    )
    booked_by_parent: Mapped["Parent | None"] = relationship(
        back_populates="extra_training_bookings"
    )
    booked_by_staff_membership: Mapped["StaffMembership | None"] = relationship(
        back_populates="created_extra_training_bookings"
    )
