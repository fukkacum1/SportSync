import enum

from sqlalchemy import Boolean, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class ScheduleSlotCoachRole(str, enum.Enum):
    COACH = "coach"
    ASSISTANT = "assistant"
    SPECIALIST = "specialist"


class GroupScheduleSlotCoach(Base):
    __tablename__ = "group_schedule_slot_coaches"
    __table_args__ = (
        UniqueConstraint(
            "group_schedule_slot_id",
            "staff_membership_id",
            name="uq_group_schedule_slot_coaches_slot_membership",
        ),
    )

    group_schedule_slot_id: Mapped[int] = mapped_column(
        ForeignKey("group_schedule_slots.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    staff_membership_id: Mapped[int] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[ScheduleSlotCoachRole] = mapped_column(
        Enum(ScheduleSlotCoachRole, name="schedule_slot_coach_role"),
        nullable=False,
        default=ScheduleSlotCoachRole.COACH,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    schedule_slot: Mapped["GroupScheduleSlot"] = relationship(
        back_populates="coach_assignments"
    )
    staff_membership: Mapped["StaffMembership"] = relationship(
        back_populates="schedule_slot_assignments"
    )
