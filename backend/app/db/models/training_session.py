import enum
from datetime import date, time

from sqlalchemy import Boolean, CheckConstraint, Date, Enum, ForeignKey, String, Text, Time, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class TrainingSessionStatus(str, enum.Enum):
    PLANNED = "planned"
    COMPLETED = "completed"
    CANCELED = "canceled"


class TrainingSession(Base):
    __tablename__ = "training_sessions"
    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "session_date",
            "start_time",
            "end_time",
            name="uq_training_sessions_group_date_time",
        ),
        CheckConstraint(
            "end_time > start_time",
            name="ck_training_sessions_end_after_start",
        ),
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    group_schedule_slot_id: Mapped[int | None] = mapped_column(
        ForeignKey("group_schedule_slots.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    hall_id: Mapped[int | None] = mapped_column(
        ForeignKey("halls.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    conducted_by_staff_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    session_date: Mapped[date] = mapped_column(
        Date,
        nullable=False,
        index=True,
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
    notes: Mapped[str | None] = mapped_column(
        Text,
        nullable=True,
    )
    status: Mapped[TrainingSessionStatus] = mapped_column(
        Enum(TrainingSessionStatus, name="training_session_status"),
        nullable=False,
        default=TrainingSessionStatus.PLANNED,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    group: Mapped["Group"] = relationship(back_populates="training_sessions")
    schedule_slot: Mapped["GroupScheduleSlot | None"] = relationship(
        back_populates="training_sessions"
    )
    hall: Mapped["Hall | None"] = relationship(back_populates="training_sessions")
    conducted_by_staff_membership: Mapped["StaffMembership | None"] = relationship(
        back_populates="conducted_training_sessions"
    )
    attendance_records: Mapped[list["AttendanceRecord"]] = relationship(
        back_populates="training_session",
        cascade="all, delete-orphan",
    )
