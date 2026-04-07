import enum
from datetime import datetime

from sqlalchemy import Boolean, DateTime, Enum, ForeignKey, String
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base
from app.db.models.staff_membership import StaffRole


class StaffInvitationStatus(str, enum.Enum):
    PENDING = "pending"
    ACCEPTED = "accepted"
    REVOKED = "revoked"
    EXPIRED = "expired"


class StaffInvitation(Base):
    __tablename__ = "staff_invitations"

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    email: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        index=True,
    )
    role: Mapped[StaffRole] = mapped_column(
        Enum(StaffRole, name="staff_role"),
        nullable=False,
    )
    invited_by_staff_membership_id: Mapped[int | None] = mapped_column(
        ForeignKey("staff_memberships.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    accepted_by_user_id: Mapped[int | None] = mapped_column(
        ForeignKey("users.id", ondelete="SET NULL"),
        nullable=True,
        index=True,
    )
    token: Mapped[str] = mapped_column(
        String(255),
        nullable=False,
        unique=True,
        index=True,
    )
    status: Mapped[StaffInvitationStatus] = mapped_column(
        Enum(StaffInvitationStatus, name="staff_invitation_status"),
        nullable=False,
        default=StaffInvitationStatus.PENDING,
    )
    expires_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True),
        nullable=False,
        index=True,
    )
    accepted_at: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True),
        nullable=True,
    )
    is_active: Mapped[bool] = mapped_column(
        Boolean,
        default=True,
        nullable=False,
    )

    club: Mapped["Club"] = relationship(back_populates="staff_invitations")
    invited_by_staff_membership: Mapped["StaffMembership | None"] = relationship(
        back_populates="created_staff_invitations"
    )
    accepted_by_user: Mapped["User | None"] = relationship(
        back_populates="accepted_staff_invitations"
    )
