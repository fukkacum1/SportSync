from sqlalchemy import Boolean, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class User(Base):
    __tablename__ = "users"

    email: Mapped[str] = mapped_column(String(255), unique=True, index=True, nullable=False)
    hashed_password: Mapped[str] = mapped_column(String(255), nullable=False)
    full_name: Mapped[str] = mapped_column(String(255), nullable=False)
    phone: Mapped[str | None] = mapped_column(String(32), nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    staff_memberships: Mapped[list["StaffMembership"]] = relationship(
        back_populates="user",
        cascade="all, delete-orphan",
    )
    accepted_staff_invitations: Mapped[list["StaffInvitation"]] = relationship(
        back_populates="accepted_by_user"
    )

