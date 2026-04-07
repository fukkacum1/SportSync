from sqlalchemy import Boolean, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Parent(Base):
    __tablename__ = "parents"

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    phone: Mapped[str] = mapped_column(String(32), nullable=False, index=True)
    email: Mapped[str | None] = mapped_column(String(255), nullable=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    club: Mapped["Club"] = relationship(back_populates="parents")
    athlete_links: Mapped[list["AthleteParentLink"]] = relationship(
        back_populates="parent",
        cascade="all, delete-orphan",
    )
    extra_training_bookings: Mapped[list["ExtraTrainingBooking"]] = relationship(
        back_populates="booked_by_parent"
    )