import enum
from datetime import time

from sqlalchemy import Boolean, CheckConstraint, Enum, ForeignKey, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base

class Weekday(str, enum.Enum):
    MONDAY = "monday"
    TUESDAY = "tuesday"
    WEDNESDAY = "wednesday"
    THURSDAY = "thursday"
    FRIDAY = "friday"
    SATURDAY = "saturday"
    SUNDAY = "sunday"


class GroupScheduleSlot(Base):
    __tablename__ = "group_schedule_slots"
    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "weekday",
            "start_time",
            "end_time",
            name="uq_group_schedule_slots_group_weekday_time",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="ck_group_schedule_slots_end_after_start",
        ),
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    hall_id: Mapped[int] = mapped_column(
        ForeignKey("halls.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    weekday: Mapped[Weekday] = mapped_column(
        Enum(Weekday, name="weekday"),
        nullable=False,
    )
    start_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )
    end_time: Mapped[time] = mapped_column(
        Time,
        nullable=False,
    )
    activity_name: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        default="Основная тренировка",
    )
    description: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    group: Mapped["Group"] = relationship(back_populates="schedule_slots")
    hall: Mapped["Hall"] = relationship(back_populates="schedule_slots")
    coach_assignments: Mapped[list["GroupScheduleSlotCoach"]] = relationship(
        back_populates="schedule_slot",
        cascade="all, delete-orphan",
    )
    training_sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="schedule_slot"
    )