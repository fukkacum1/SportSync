import enum

from sqlalchemy import Boolean, Enum, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class GroupCoachRole(str, enum.Enum):
    COACH = "coach"
    ASSISTANT = "assistant"
    SPECIALIST = "specialist"


class GroupCoachAssignment(Base):
    __tablename__ = "group_coach_assignments"
    __table_args__ = (
        UniqueConstraint(
            "group_id",
            "staff_membership_id",
            name="uq_group_coach_assignments_group_membership",
        ),
    )

    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    staff_membership_id: Mapped[int] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    role: Mapped[GroupCoachRole] = mapped_column(
        Enum(GroupCoachRole, name="group_coach_role"),
        nullable=False,
        default=GroupCoachRole.COACH,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    group: Mapped["Group"] = relationship(back_populates="coach_assignments")
    staff_membership: Mapped["StaffMembership"] = relationship(
        back_populates="group_assignments"
    )
