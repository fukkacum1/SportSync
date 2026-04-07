import enum

from sqlalchemy import Boolean, Enum, ForeignKey, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AttendanceStatus(str, enum.Enum):
    PRESENT = "present"
    ABSENT = "absent"
    EXCUSED = "excused"


class AttendanceRecord(Base):
    __tablename__ = "attendance_records"
    __table_args__ = (
        UniqueConstraint(
            "training_session_id",
            "athlete_id",
            name="uq_attendance_records_session_athlete",
        ),
    )

    training_session_id: Mapped[int] = mapped_column(
        ForeignKey("training_sessions.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    athlete_id: Mapped[int] = mapped_column(
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    marked_by_staff_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    status: Mapped[AttendanceStatus] = mapped_column(
        Enum(AttendanceStatus, name="attendance_status"),
        nullable=False,
        default=AttendanceStatus.PRESENT,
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

    training_session: Mapped["TrainingSession"] = relationship(
        back_populates="attendance_records"
    )
    athlete: Mapped["Athlete"] = relationship(back_populates="attendance_records")
    marked_by_staff_membership: Mapped["StaffMembership | None"] = relationship(
        back_populates="marked_attendance_records"
    )
