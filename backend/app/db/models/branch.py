from sqlalchemy import Boolean, ForeignKey, String, Text, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Branch(Base):
    __tablename__ = "branches"
    __table_args__ = (
        UniqueConstraint("club_id", "name", name="uq_branches_club_name"),
    )

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    name: Mapped[str] = mapped_column(String(255), nullable=False)
    address: Mapped[str] = mapped_column(String(255), nullable=False)
    working_hours: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    club: Mapped["Club"] = relationship(back_populates="branches")
    halls: Mapped[list["Hall"]] = relationship(
        back_populates="branch",
        cascade="all, delete-orphan",
    )
    directions: Mapped[list["Direction"]] = relationship(
        back_populates="branch",
        cascade="all, delete-orphan",
    )
    staff_assignments: Mapped[list["StaffBranchAssignment"]] = relationship(
        back_populates="branch",
        cascade="all, delete-orphan",
    )
