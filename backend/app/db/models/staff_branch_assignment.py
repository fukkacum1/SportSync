from sqlalchemy import Boolean, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class StaffBranchAssignment(Base):
    __tablename__ = "staff_branch_assignments"
    __table_args__ = (
        UniqueConstraint(
            "staff_membership_id",
            "branch_id",
            name="uq_staff_branch_assignments_membership_branch",
        ),
    )

    staff_membership_id: Mapped[int] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    branch_id: Mapped[int] = mapped_column(
        ForeignKey("branches.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    staff_membership: Mapped["StaffMembership"] = relationship(
        back_populates="branch_assignments"
    )
    branch: Mapped["Branch"] = relationship(
        back_populates="staff_assignments"
    )
