import enum

from sqlalchemy import Boolean, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class StaffRole(str, enum.Enum):
    OWNER = "owner"
    ADMIN = "admin"
    COACH = "coach"


class StaffMembership(Base):
    __tablename__ = "staff_memberships"
    __table_args__ = (
        UniqueConstraint("user_id", "club_id", name="uq_staff_memberships_user_club"),
    )

    user_id: Mapped[int] = mapped_column(
        ForeignKey("users.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[StaffRole] = mapped_column(
        Enum(StaffRole, name="staff_role"),
        nullable=False,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    user: Mapped["User"] = relationship(back_populates="staff_memberships")
    club: Mapped["Club"] = relationship(back_populates="staff_memberships")

    branch_assignments: Mapped[list["StaffBranchAssignment"]] = relationship(
        back_populates="staff_membership",
        cascade="all, delete-orphan",
    )
    group_assignments: Mapped[list["GroupCoachAssignment"]] = relationship(
        back_populates="staff_membership",
        cascade="all, delete-orphan",
    )
    schedule_slot_assignments: Mapped[list["GroupScheduleSlotCoach"]] = relationship(
        back_populates="staff_membership",
        cascade="all, delete-orphan",
    )
    uploaded_documents: Mapped[list["AthleteDocument"]] = relationship(
        back_populates="uploaded_by_staff_membership"
    )
    conducted_training_sessions: Mapped[list["TrainingSession"]] = relationship(
        back_populates="conducted_by_staff_membership"
    )
    marked_attendance_records: Mapped[list["AttendanceRecord"]] = relationship(
        back_populates="marked_by_staff_membership"
    )
    extra_training_slots: Mapped[list["ExtraTrainingSlot"]] = relationship(
        back_populates="coach_staff_membership"
    )
    created_extra_training_bookings: Mapped[list["ExtraTrainingBooking"]] = relationship(
        back_populates="booked_by_staff_membership"
    )
    created_staff_invitations: Mapped[list["StaffInvitation"]] = relationship(
        back_populates="invited_by_staff_membership"
    )
