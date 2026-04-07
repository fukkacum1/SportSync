from datetime import date

from sqlalchemy import Boolean, CheckConstraint, Date, ForeignKey, UniqueConstraint
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.db.database import Base


class AthleteGroupAssignment(Base):
    __tablename__ = "athlete_group_assignments"
    __table_args__ = (
        UniqueConstraint(
            "athlete_id",
            "group_id",
            "start_date",
            name="uq_athlete_group_assignments_athlete_group_start",
        ),
        CheckConstraint(
            "end_date IS NULL OR end_date >= start_date",
            name="ck_athlete_group_assignments_end_not_before_start",
        ),
    )

    athlete_id: Mapped[int] = mapped_column(
        ForeignKey("athletes.id", ondelete="CASCADE"),
        nullable=False,
        index=True,
    )
    group_id: Mapped[int] = mapped_column(
        ForeignKey("groups.id", ondelete="RESTRICT"),
        nullable=False,
        index=True,
    )
    start_date: Mapped[date] = mapped_column(Date, nullable=False)
    end_date: Mapped[date | None] = mapped_column(Date, nullable=True)
    is_active: Mapped[bool] = mapped_column(Boolean, default=True, nullable=False)

    athlete: Mapped["Athlete"] = relationship(back_populates="group_assignments")
    group: Mapped["Group"] = relationship(back_populates="athlete_assignments")
