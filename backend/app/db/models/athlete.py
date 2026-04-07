from datetime import date

from sqlalchemy import Boolean, Date, ForeignKey, String, Text
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class Athlete(Base):
    __tablename__ = "athletes"

    club_id: Mapped[int] = mapped_column(
        ForeignKey("clubs.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    full_name: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    birth_date: Mapped[date] = mapped_column(Date, nullable=False, index=True)
    notes: Mapped[str | None] = mapped_column(Text, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    club: Mapped["Club"] = relationship(back_populates="athletes")
    parent_links: Mapped[list["AthleteParentLink"]] = relationship(
        back_populates="athlete",
        cascade="all, delete-orphan",
    )
    group_assignments: Mapped[list["AthleteGroupAssignment"]] = relationship(
        back_populates="athlete",
        cascade="all, delete-orphan",
    )
    documents: Mapped[list["AthleteDocument"]] = relationship(
        back_populates="athlete",
        cascade="all, delete-orphan",
    )
    attendance_records: Mapped[list["AttendanceRecord"]] = relationship(
        back_populates="athlete",
        cascade="all, delete-orphan",
    )
    extra_training_bookings: Mapped[list["ExtraTrainingBooking"]] = relationship(
        back_populates="athlete",
        cascade="all, delete-orphan",
    )
