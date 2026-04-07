from sqlalchemy import Boolean, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Club(Base):
    __tablename__ = "clubs"

    name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    description: Mapped[str | None] = mapped_column(Text, nullable=True)
    contact_email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    contact_phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    timezone: Mapped[str] = mapped_column(String(64), default="Europe/Moscow", nullable=False)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    staff_memberships: Mapped[list["StaffMembership"]] = relationship(
        back_populates="club",
        cascade="all, delete-orphan",
    )
    branches: Mapped[list["Branch"]] = relationship(
        back_populates="club",
        cascade="all, delete-orphan",
    )
    parents: Mapped[list["Parent"]] = relationship(
        back_populates="club",
        cascade="all, delete-orphan",
    )
    athletes: Mapped[list["Athlete"]] = relationship(
        back_populates="club",
        cascade="all, delete-orphan",
    )
    staff_invitations: Mapped[list["StaffInvitation"]] = relationship(
        back_populates="club",
        cascade="all, delete-orphan",
    )

